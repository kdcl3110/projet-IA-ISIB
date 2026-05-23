"""
Abalone — Interface Graphique Pygame
=====================================
Interface graphique pour jouer a Abalone contre l'IA.
Utilise pygame pour le rendu hexagonal, la selection par clic,
et le calcul IA dans un thread separe.

Lancer via : python play.py  (puis choisir mode Graphique)
"""

import math
import time
import threading

import pygame

from abalone import config
from abalone.grid import Hex, HexBlock, AbaloneGrid, IllegalMove
from abalone.ai import alphabeta_edu

# ========================================================================== #
#  Constantes visuelles                                                       #
# ========================================================================== #

WINDOW_WIDTH = 900
WINDOW_HEIGHT = 750
HEX_SIZE = 32
FPS = 30

# Couleurs
COL_BG = (45, 30, 20)
COL_CELL = (90, 65, 45)
COL_CELL_BORDER = (60, 42, 28)
COL_BLACK_MARBLE = (30, 30, 35)
COL_BLACK_MID = (50, 50, 60)
COL_BLACK_HIGHLIGHT = (90, 90, 105)
COL_WHITE_MARBLE = (230, 225, 215)
COL_WHITE_SHADOW = (180, 175, 165)
COL_WHITE_HIGHLIGHT = (255, 252, 245)
COL_SELECTION = (255, 215, 0)
COL_VALID = (100, 200, 100)
COL_TEXT = (240, 235, 220)
COL_HUD_BG = (35, 25, 15)
COL_MSG_BG = (35, 25, 15)
COL_BUTTON = (100, 70, 45)
COL_BUTTON_HOVER = (130, 95, 60)
COL_BUTTON_TEXT = (240, 235, 220)
COL_CAPTURE_ON = (200, 50, 50)
COL_CAPTURE_OFF = (80, 60, 40)
COL_SUBTLE = (160, 150, 130)

# Centre du plateau sur l'ecran
BOARD_CENTER = (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 20)


# ========================================================================== #
#  Conversion hex <-> pixel (pointy-top)                                      #
# ========================================================================== #

def hex_to_pixel(h, center, size):
    """Convertit des coordonnees hex axiales (x, z) en position pixel."""
    x = h.x if hasattr(h, 'x') else h[0]
    z = h.z if hasattr(h, 'z') else h[1]
    px = size * math.sqrt(3) * (x + z / 2.0)
    py = size * 1.5 * z
    return (center[0] + px, center[1] + py)


def pixel_to_hex(pos, center, size):
    """Convertit une position pixel en coordonnees hex (arrondi au plus proche)."""
    px = (pos[0] - center[0]) / size
    py = (pos[1] - center[1]) / size
    q = math.sqrt(3) / 3 * px - 1.0 / 3 * py
    r = 2.0 / 3 * py
    return _hex_round(q, r)


def _hex_round(q, r):
    """Arrondit des coordonnees hex fractionnaires au hex le plus proche."""
    s = -q - r
    rq, rr, rs = round(q), round(r), round(s)
    dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
    if dq > dr and dq > ds:
        rq = -rr - rs
    elif dr > ds:
        rr = -rq - rs
    return Hex(int(rq), int(rr))


# ========================================================================== #
#  Fonctions de dessin                                                        #
# ========================================================================== #

def _hex_corners(center, size):
    """Retourne les 6 coins d'un hexagone pointy-top."""
    corners = []
    for i in range(6):
        angle = math.radians(60 * i - 30)
        corners.append((
            center[0] + size * math.cos(angle),
            center[1] + size * math.sin(angle),
        ))
    return corners


def draw_hex_cell(surface, pixel_center, size, color, border_color=None):
    """Dessine un hexagone (case du plateau)."""
    corners = _hex_corners(pixel_center, size)
    pygame.draw.polygon(surface, color, corners)
    if border_color:
        pygame.draw.polygon(surface, border_color, corners, 2)


def draw_marble(surface, pixel_center, radius, is_black):
    """Dessine une bille avec effet 3D (cercles superposes gradient)."""
    cx, cy = int(pixel_center[0]), int(pixel_center[1])
    if is_black:
        pygame.draw.circle(surface, COL_BLACK_MARBLE, (cx, cy), radius)
        pygame.draw.circle(surface, COL_BLACK_MID, (cx, cy), radius - 2)
        pygame.draw.circle(surface, COL_BLACK_HIGHLIGHT,
                           (cx - radius // 4, cy - radius // 4), radius // 3)
    else:
        pygame.draw.circle(surface, COL_WHITE_SHADOW, (cx + 1, cy + 1), radius)
        pygame.draw.circle(surface, COL_WHITE_MARBLE, (cx, cy), radius - 1)
        pygame.draw.circle(surface, COL_WHITE_HIGHLIGHT,
                           (cx - radius // 4, cy - radius // 4), radius // 3)


def draw_board(surface, grid, selected):
    """Dessine le plateau complet : cases, billes, surbrillance selection."""
    for h in grid:
        px, py = hex_to_pixel(h, BOARD_CENTER, HEX_SIZE)
        state = grid[h]

        # Case de fond (creux subtil)
        draw_hex_cell(surface, (px, py), HEX_SIZE - 1, COL_CELL, COL_CELL_BORDER)

        # Bille
        if state is not None:
            is_black = (state == config.BLACK)
            draw_marble(surface, (px, py), HEX_SIZE - 6, is_black)

        # Surbrillance selection (anneau dore par-dessus la bille)
        if h in selected:
            corners = _hex_corners((px, py), HEX_SIZE - 1)
            pygame.draw.polygon(surface, COL_SELECTION, corners, 3)

    # Indicateurs de coups valides pour la selection courante
    if selected:
        block = HexBlock(selected)
        joueur = grid[selected[0]]
        for d in Hex.directions:
            try:
                copie = grid.deep_copy()
                copie.query.move(block, d)
            except (IllegalMove, Exception):
                continue
            # Le coup est valide : dessiner un petit cercle sur la case cible
            target = selected[0] + Hex(*d)
            if target in grid:
                tx, ty = hex_to_pixel(target, BOARD_CENTER, HEX_SIZE)
                pygame.draw.circle(surface, COL_VALID,
                                   (int(tx), int(ty)), 6)


def draw_hud(surface, grid, tour, joueur_actuel, couleur_humain,
             ia_stats, font, small_font):
    """Dessine le panneau d'information en haut."""
    pygame.draw.rect(surface, COL_HUD_BG, (0, 0, WINDOW_WIDTH, 80))
    pygame.draw.line(surface, COL_CELL_BORDER, (0, 80), (WINDOW_WIDTH, 80), 2)

    nb_noir = grid.query.marbles(config.BLACK, True)
    nb_blanc = grid.query.marbles(config.WHITE, True)
    captures_par_noir = 14 - nb_blanc
    captures_par_blanc = 14 - nb_noir
    seuil = 6

    # Tour (centre haut)
    tour_text = font.render(f"Tour {tour}", True, COL_TEXT)
    surface.blit(tour_text,
                 (WINDOW_WIDTH // 2 - tour_text.get_width() // 2, 5))

    # --- Info Noir (gauche) ---
    noir_label = small_font.render(f"Noir : {nb_noir} billes", True, COL_TEXT)
    noir_cap = small_font.render(
        f"Captures : {captures_par_noir}/{seuil}", True, COL_TEXT)
    surface.blit(noir_label, (20, 30))
    surface.blit(noir_cap, (20, 52))
    for i in range(seuil):
        c = COL_CAPTURE_ON if i < captures_par_noir else COL_CAPTURE_OFF
        pygame.draw.circle(surface, c, (180 + i * 18, 58), 6)

    # --- Info Blanc (droite) ---
    blanc_label = small_font.render(f"Blanc : {nb_blanc} billes", True, COL_TEXT)
    blanc_cap = small_font.render(
        f"Captures : {captures_par_blanc}/{seuil}", True, COL_TEXT)
    surface.blit(blanc_label, (WINDOW_WIDTH - 200, 30))
    surface.blit(blanc_cap, (WINDOW_WIDTH - 200, 52))
    for i in range(seuil):
        c = COL_CAPTURE_ON if i < captures_par_blanc else COL_CAPTURE_OFF
        pygame.draw.circle(surface, c, (WINDOW_WIDTH - 40 - seuil * 18 + i * 18, 58), 6)

    # Joueur actuel (centre)
    joueur_str = "Noir" if joueur_actuel == config.BLACK else "Blanc"
    role_str = "(Vous)" if joueur_actuel == couleur_humain else "(IA)"
    jt = small_font.render(f"{joueur_str} {role_str}", True, COL_SELECTION)
    surface.blit(jt, (WINDOW_WIDTH // 2 - jt.get_width() // 2, 52))

    # Stats IA
    if ia_stats:
        st = small_font.render(
            f"IA : {ia_stats.get('noeuds', 0)} noeuds, "
            f"{ia_stats.get('temps', 0):.1f}s",
            True, COL_SUBTLE)
        surface.blit(st, (WINDOW_WIDTH // 2 - st.get_width() // 2, 30))


def draw_message(surface, text, font):
    """Dessine une barre de message en bas de l'ecran."""
    pygame.draw.rect(surface, COL_MSG_BG,
                     (0, WINDOW_HEIGHT - 40, WINDOW_WIDTH, 40))
    pygame.draw.line(surface, COL_CELL_BORDER,
                     (0, WINDOW_HEIGHT - 40), (WINDOW_WIDTH, WINDOW_HEIGHT - 40), 2)
    if text:
        msg_surf = font.render(text, True, COL_TEXT)
        surface.blit(msg_surf,
                     (WINDOW_WIDTH // 2 - msg_surf.get_width() // 2,
                      WINDOW_HEIGHT - 32))


# ========================================================================== #
#  Boutons                                                                    #
# ========================================================================== #

def _draw_button(surface, rect, text, font, hovered=False):
    """Dessine un bouton cliquable."""
    color = COL_BUTTON_HOVER if hovered else COL_BUTTON
    pygame.draw.rect(surface, color, rect, border_radius=8)
    pygame.draw.rect(surface, COL_CELL_BORDER, rect, 2, border_radius=8)
    ts = font.render(text, True, COL_BUTTON_TEXT)
    surface.blit(ts, ts.get_rect(center=rect.center))


# ========================================================================== #
#  Ecrans de menu                                                             #
# ========================================================================== #

def _ecran_menu(screen, font, big_font):
    """Menu principal. Retourne 'play', 'rules' ou 'quit'."""
    buttons = {
        'play':  pygame.Rect(WINDOW_WIDTH // 2 - 150, 300, 300, 50),
        'rules': pygame.Rect(WINDOW_WIDTH // 2 - 150, 370, 300, 50),
        'quit':  pygame.Rect(WINDOW_WIDTH // 2 - 150, 440, 300, 50),
    }
    labels = {
        'play': 'Nouvelle partie',
        'rules': 'Regles du jeu',
        'quit': 'Quitter',
    }
    clock = pygame.time.Clock()
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 'quit'
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for key, rect in buttons.items():
                    if rect.collidepoint(event.pos):
                        return key

        screen.fill(COL_BG)
        title = big_font.render("ABALONE", True, COL_SELECTION)
        screen.blit(title, (WINDOW_WIDTH // 2 - title.get_width() // 2, 120))
        sub = font.render("Humain vs IA — Alpha-Beta", True, COL_TEXT)
        screen.blit(sub, (WINDOW_WIDTH // 2 - sub.get_width() // 2, 200))
        for key, rect in buttons.items():
            _draw_button(screen, rect, labels[key], font, rect.collidepoint(mouse))
        pygame.display.flip()
        clock.tick(FPS)


def _ecran_difficulte(screen, font, big_font):
    """Choix de difficulte. Retourne 1, 2, 3 ou None (quit)."""
    buttons = {
        1: pygame.Rect(WINDOW_WIDTH // 2 - 150, 280, 300, 50),
        2: pygame.Rect(WINDOW_WIDTH // 2 - 150, 350, 300, 50),
        3: pygame.Rect(WINDOW_WIDTH // 2 - 150, 420, 300, 50),
    }
    labels = {
        1: 'Facile (profondeur 1)',
        2: 'Moyen (profondeur 2)',
        3: 'Difficile (profondeur 3)',
    }
    clock = pygame.time.Clock()
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for key, rect in buttons.items():
                    if rect.collidepoint(event.pos):
                        return key

        screen.fill(COL_BG)
        t = big_font.render("Difficulte", True, COL_TEXT)
        screen.blit(t, (WINDOW_WIDTH // 2 - t.get_width() // 2, 150))
        for key, rect in buttons.items():
            _draw_button(screen, rect, labels[key], font, rect.collidepoint(mouse))
        pygame.display.flip()
        clock.tick(FPS)


def _ecran_couleur(screen, font, big_font):
    """Choix de couleur. Retourne config.BLACK, config.WHITE ou None."""
    buttons = {
        config.BLACK: pygame.Rect(WINDOW_WIDTH // 2 - 150, 300, 300, 50),
        config.WHITE: pygame.Rect(WINDOW_WIDTH // 2 - 150, 380, 300, 50),
    }
    labels = {
        config.BLACK: 'Noir (commence en premier)',
        config.WHITE: 'Blanc',
    }
    clock = pygame.time.Clock()
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return None
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for key, rect in buttons.items():
                    if rect.collidepoint(event.pos):
                        return key

        screen.fill(COL_BG)
        t = big_font.render("Votre couleur", True, COL_TEXT)
        screen.blit(t, (WINDOW_WIDTH // 2 - t.get_width() // 2, 150))
        info = font.render("Le Noir commence toujours", True, COL_SUBTLE)
        screen.blit(info, (WINDOW_WIDTH // 2 - info.get_width() // 2, 220))
        for key, rect in buttons.items():
            _draw_button(screen, rect, labels[key], font, rect.collidepoint(mouse))
        pygame.display.flip()
        clock.tick(FPS)


def _ecran_regles(screen, font, small_font):
    """Affiche les regles du jeu. Retourne quand l'utilisateur quitte."""
    regles = [
        "REGLES D'ABALONE",
        "",
        "Objectif : Pousser 6 billes adverses hors du plateau.",
        "",
        "Deplacements :",
        "  - Selectionnez 1, 2 ou 3 billes alignees (clic gauche).",
        "  - Cliquez sur une case adjacente pour indiquer la direction.",
        "  - Clic droit ou Echap pour deselectionner.",
        "",
        "Poussee (Sumito) :",
        "  - 2 contre 1, 3 contre 1, ou 3 contre 2.",
        "  - Les billes poussees hors du plateau sont capturees.",
        "",
        "Victoire : Premier joueur a capturer 6 billes.",
    ]
    back_btn = pygame.Rect(WINDOW_WIDTH // 2 - 100, WINDOW_HEIGHT - 80, 200, 45)
    clock = pygame.time.Clock()

    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if back_btn.collidepoint(event.pos):
                    return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return

        screen.fill(COL_BG)
        y = 60
        for line in regles:
            if line == regles[0]:
                ts = font.render(line, True, COL_SELECTION)
            else:
                ts = small_font.render(line, True, COL_TEXT)
            screen.blit(ts, (80, y))
            y += 35
        _draw_button(screen, back_btn, "Retour", font, back_btn.collidepoint(mouse))
        pygame.display.flip()
        clock.tick(FPS)


def _ecran_victoire(screen, font, big_font, gagnant_str, est_humain):
    """Ecran de fin. Retourne 'menu' ou 'quit'."""
    buttons = {
        'menu': pygame.Rect(WINDOW_WIDTH // 2 - 150, 400, 300, 50),
        'quit': pygame.Rect(WINDOW_WIDTH // 2 - 150, 470, 300, 50),
    }
    clock = pygame.time.Clock()
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return 'quit'
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for key, rect in buttons.items():
                    if rect.collidepoint(event.pos):
                        return key

        screen.fill(COL_BG)
        if est_humain:
            msg1 = "Felicitations !"
            msg2 = f"Vous ({gagnant_str}) avez gagne !"
        else:
            msg1 = "Defaite..."
            msg2 = f"L'IA ({gagnant_str}) a gagne."
        t1 = big_font.render(msg1, True, COL_SELECTION)
        screen.blit(t1, (WINDOW_WIDTH // 2 - t1.get_width() // 2, 180))
        t2 = font.render(msg2, True, COL_TEXT)
        screen.blit(t2, (WINDOW_WIDTH // 2 - t2.get_width() // 2, 280))
        _draw_button(screen, buttons['menu'], "Retour au menu", font,
                     buttons['menu'].collidepoint(mouse))
        _draw_button(screen, buttons['quit'], "Quitter", font,
                     buttons['quit'].collidepoint(mouse))
        pygame.display.flip()
        clock.tick(FPS)


# ========================================================================== #
#  Logique d'interaction joueur                                              #
# ========================================================================== #

def _handle_click(grid, joueur, selected, clicked_hex):
    """
    Gere un clic gauche. Retourne (new_selected, coup_joue, erreur).
    - coup_joue : (block, direction) si un coup est applique, sinon None.
    - erreur : message d'erreur ou None.
    """
    if clicked_hex not in grid:
        return selected, None, None

    cell_state = grid[clicked_hex]

    # --- Clic sur une bille alliee : toggle selection ---
    if cell_state == joueur:
        if clicked_hex in selected:
            new_sel = [h for h in selected if h != clicked_hex]
            return new_sel, None, None
        if len(selected) >= 3:
            return selected, None, "Maximum 3 billes."
        new_sel = selected + [clicked_hex]
        if len(new_sel) > 1 and not HexBlock(new_sel).is_valid():
            return selected, None, "Groupe invalide (non aligne ou non adjacent)."
        return new_sel, None, None

    # --- Clic sur case non-alliee : tenter un mouvement ---
    if not selected:
        return selected, None, None

    block = HexBlock(selected)

    # Trouver la direction depuis une bille selectionnee adjacente
    direction = None
    for sel_hex in selected:
        if sel_hex.is_adjacent(clicked_hex):
            d = sel_hex.direction(clicked_hex)
            if d in Hex.directions:
                direction = d
                break

    if direction is None:
        return selected, None, "Cliquez sur une case adjacente a vos billes."

    # Valider le coup sur une copie
    try:
        copie = grid.deep_copy()
        copie.query.move(block, direction)
    except IllegalMove as e:
        return selected, None, f"Coup illegal : {e}"

    # Coup valide : appliquer sur le vrai plateau
    grid.move(block, direction)
    return [], (block, direction), None


# ========================================================================== #
#  Thread IA                                                                  #
# ========================================================================== #

def _run_ia(grid_copy, joueur, profondeur, result_holder):
    """Fonction executee dans un thread pour le calcul IA."""
    alphabeta_edu.compteur_noeuds = 0
    debut = time.time()
    score, coup = alphabeta_edu.alphabeta_edu(
        grid_copy, profondeur, joueur, -math.inf, math.inf
    )
    duree = time.time() - debut
    result_holder[0] = {
        'coup': coup,
        'score': score,
        'noeuds': alphabeta_edu.compteur_noeuds,
        'temps': duree,
    }


# ========================================================================== #
#  Boucle principale GUI                                                      #
# ========================================================================== #

def lancer_gui():
    """Point d'entree de l'interface graphique pygame."""
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Abalone — Humain vs IA")

    font = pygame.font.SysFont("Arial", 22)
    small_font = pygame.font.SysFont("Arial", 16)
    big_font = pygame.font.SysFont("Arial", 48, bold=True)

    running = True
    while running:
        # --- Menu principal ---
        choix = _ecran_menu(screen, font, big_font)
        if choix == 'quit':
            break
        if choix == 'rules':
            _ecran_regles(screen, font, small_font)
            continue

        # --- Configuration de la partie ---
        profondeur = _ecran_difficulte(screen, font, big_font)
        if profondeur is None:
            break
        couleur_humain = _ecran_couleur(screen, font, big_font)
        if couleur_humain is None:
            break

        # --- Initialisation du jeu ---
        positions = config.initialize('standard')
        grid = AbaloneGrid(positions)
        joueur_actuel = config.BLACK
        tour = 1

        selected = []
        message = "Selectionnez vos billes puis cliquez la direction."
        message_timer = 0
        ia_stats = {}

        ia_result = [None]
        ia_thinking = False
        gagnant = None

        clock = pygame.time.Clock()

        # --- Boucle de jeu ---
        while gagnant is None:
            dt = clock.tick(FPS)
            est_humain = (joueur_actuel == couleur_humain)

            # Timer message temporaire
            if message_timer > 0:
                message_timer -= dt
                if message_timer <= 0:
                    if est_humain and not ia_thinking:
                        message = ""
                    message_timer = 0

            # --- Evenements ---
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return

                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    selected = []
                    message = ""

                if (event.type == pygame.MOUSEBUTTONDOWN
                        and est_humain and not ia_thinking):
                    if event.button == 3:  # Clic droit
                        selected = []
                        message = ""
                    elif event.button == 1:  # Clic gauche
                        clicked = pixel_to_hex(event.pos, BOARD_CENTER, HEX_SIZE)
                        selected, coup, erreur = _handle_click(
                            grid, joueur_actuel, selected, clicked)

                        if erreur:
                            message = erreur
                            message_timer = 2000
                        elif coup is not None:
                            message = ""
                            # Verifier victoire
                            if grid.query.check_win(joueur_actuel):
                                gagnant = joueur_actuel
                            else:
                                joueur_actuel = not joueur_actuel
                                tour += 1

            if gagnant is not None:
                break

            # --- Tour de l'IA ---
            if not est_humain and not ia_thinking:
                ia_thinking = True
                ia_result[0] = None
                grid_copy = grid.deep_copy()
                t = threading.Thread(
                    target=_run_ia,
                    args=(grid_copy, joueur_actuel, profondeur, ia_result),
                    daemon=True,
                )
                t.start()

            # Verifier si l'IA a termine
            if ia_thinking and ia_result[0] is not None:
                ia_thinking = False
                result = ia_result[0]
                ia_stats = {
                    'noeuds': result['noeuds'],
                    'temps': result['temps'],
                }
                coup = result['coup']
                if coup != -1:
                    block, direction = coup
                    grid.move(block, direction)
                    if grid.query.check_win(joueur_actuel):
                        gagnant = joueur_actuel
                    else:
                        joueur_actuel = not joueur_actuel
                        tour += 1
                        message = "A vous de jouer !"
                        message_timer = 2000
                else:
                    message = "L'IA ne peut plus jouer !"
                    message_timer = 3000

            # Animation pensee IA
            if ia_thinking:
                dots = "." * (1 + (pygame.time.get_ticks() // 500) % 3)
                message = f"L'IA reflechit{dots}"

            # --- Dessin ---
            screen.fill(COL_BG)
            draw_board(screen, grid, selected)
            draw_hud(screen, grid, tour, joueur_actuel, couleur_humain,
                     ia_stats, font, small_font)
            draw_message(screen, message, small_font)
            pygame.display.flip()

        # --- Fin de partie ---
        if gagnant is not None:
            # Dernier dessin avec plateau final
            screen.fill(COL_BG)
            draw_board(screen, grid, [])
            draw_hud(screen, grid, tour, gagnant, couleur_humain,
                     ia_stats, font, small_font)
            draw_message(screen, "", small_font)
            pygame.display.flip()

            gagnant_str = "Noir" if gagnant == config.BLACK else "Blanc"
            est_humain_gagnant = (gagnant == couleur_humain)
            result = _ecran_victoire(screen, font, big_font,
                                     gagnant_str, est_humain_gagnant)
            if result == 'quit':
                break
            # 'menu' → retour au debut de la boucle while running

    pygame.quit()
