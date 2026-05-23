"""
Abalone — Humain vs IA (Minimax Alpha-Beta)
============================================
Point d'entree pour jouer a Abalone en terminal.
Le joueur humain affronte une IA basee sur l'algorithme
Minimax avec elagage Alpha-Beta.

Lancer avec : python play.py
"""

import math
import time

from abalone import config
from abalone.grid import Hex, HexBlock, AbaloneGrid, BaseGrid, IllegalMove
from abalone.ai import alphabeta_edu

# ========================================================================== #
#  Systeme de coordonnees                                                     #
# ========================================================================== #
# Lignes : I (haut, z=-4) a A (bas, z=4)
# Colonnes : 1, 2, 3, ... (gauche a droite, mappees sur axis_range(z))
#
# Exemple : E5 = centre du plateau = Hex(0, 0)

# Correspondance lettre <-> valeur z
LIGNES = ['I', 'H', 'G', 'F', 'E', 'D', 'C', 'B', 'A']
#  z :     -4   -3   -2   -1    0    1    2    3    4

# Directions hexagonales (nom -> tuple (x, z))
DIRECTIONS = {
    'NE': (1, -1),
    'E':  (1, 0),
    'SE': (0, 1),
    'SW': (-1, 1),
    'W':  (-1, 0),
    'NW': (0, -1),
}


def lettre_vers_z(lettre):
    """Convertit une lettre de ligne (I-A) en valeur z."""
    lettre = lettre.upper()
    idx = LIGNES.index(lettre)  # I=0, H=1, ..., A=8
    return idx - 4              # I=-4, H=-3, ..., A=4


def z_vers_lettre(z):
    """Convertit une valeur z en lettre de ligne."""
    return LIGNES[z + 4]


def coordonnee_vers_hex(grid, coord):
    """
    Convertit une coordonnee lisible (ex: 'E5') en Hex interne.

    Parametres
    ----------
    grid  : BaseGrid — le plateau (pour connaitre les plages d'axes).
    coord : str — coordonnee au format 'E5', 'I3', etc.

    Retourne
    --------
    Hex — la case correspondante.
    """
    coord = coord.strip().upper()
    lettre = coord[0]
    numero = int(coord[1:])

    z = lettre_vers_z(lettre)
    # Les colonnes 1, 2, 3, ... correspondent aux valeurs x de axis_range(z)
    valeurs_x = list(grid.axis_range(z))
    # Le numero de colonne commence a 1
    x = valeurs_x[numero - 1]
    return Hex(x, z)


def hex_vers_coordonnee(grid, h):
    """
    Convertit un Hex interne en coordonnee lisible (ex: 'E5').
    """
    z = h.z
    lettre = z_vers_lettre(z)
    valeurs_x = list(grid.axis_range(z))
    numero = valeurs_x.index(h.x) + 1
    return f"{lettre}{numero}"


# ========================================================================== #
#  Affichage du plateau                                                       #
# ========================================================================== #

# Symboles pour un affichage clair en terminal monospace
SYM_BLACK = '(B)'
SYM_WHITE = '(W)'
SYM_EMPTY = ' . '

REPR = {
    config.BLACK: SYM_BLACK,
    config.WHITE: SYM_WHITE,
    None: SYM_EMPTY,
}


def afficher_plateau(grid):
    """
    Affiche le plateau hexagonal avec :
    - Lettre de ligne a gauche
    - Numeros de colonnes a droite
    - Indentation pour donner la forme hexagonale
    """
    r = grid.radius  # 5
    max_cases = 2 * r - 1  # 9 cases pour la ligne E (la plus large)

    print()
    print("    " + "-" * (max_cases * 4 + 3))

    for z in grid.axis_range():
        lettre = z_vers_lettre(z)
        valeurs_x = list(grid.axis_range(z))
        nb_cases = len(valeurs_x)

        # Indentation : chaque case manquante par rapport a la ligne E
        # decale de 2 espaces (la moitie de la largeur d'une case)
        marge = (max_cases - nb_cases) * 2

        # Construire la ligne de billes
        cases = " ".join(REPR[grid[Hex(x, z)]] for x in valeurs_x)

        # Numeros de colonnes a droite (plage)
        col_info = f"1-{nb_cases}"

        print(f"    {' ' * marge} {lettre}  {cases}   {col_info}")

    print("    " + "-" * (max_cases * 4 + 3))
    print("    Colonnes : numerotees de gauche (1) a droite.")
    print()


# ========================================================================== #
#  Saisie du coup humain                                                      #
# ========================================================================== #

def saisir_coup_humain(grid, joueur):
    """
    Demande au joueur humain de saisir un coup.

    Format attendu :
    - Billes : ex. 'E5' ou 'E5 E6' ou 'E5 E6 E7' (1 a 3 billes alignees)
    - Direction : ex. 'NE', 'E', 'SE', 'SW', 'W', 'NW'

    Retourne
    --------
    (HexBlock, direction) — le coup valide saisi.
    """
    couleur = "Noir (B)" if joueur == config.BLACK else "Blanc (W)"

    while True:
        print(f"Tour de {couleur}")
        print("Directions possibles : NE, E, SE, SW, W, NW")
        print("Entrez vos billes puis la direction.")
        print("  Exemple : E5 E6 NE  (deplace E5-E6 vers Nord-Est)")
        print("  Exemple : E5 NE     (deplace E5 vers Nord-Est)")
        print()

        saisie = input("> ").strip().upper()
        if not saisie:
            print("Erreur : saisie vide. Reessayez.\n")
            continue

        parties = saisie.split()

        # La derniere partie est la direction
        if len(parties) < 2:
            print("Erreur : entrez au moins une bille et une direction.\n")
            continue

        nom_direction = parties[-1]
        noms_billes = parties[:-1]

        # Valider la direction
        if nom_direction not in DIRECTIONS:
            print(f"Erreur : direction '{nom_direction}' invalide.")
            print(f"  Directions valides : {', '.join(DIRECTIONS.keys())}\n")
            continue

        direction = DIRECTIONS[nom_direction]

        # Valider le nombre de billes (1 a 3)
        if len(noms_billes) < 1 or len(noms_billes) > 3:
            print("Erreur : vous devez selectionner entre 1 et 3 billes.\n")
            continue

        # Convertir les coordonnees en Hex
        try:
            hexes = [coordonnee_vers_hex(grid, b) for b in noms_billes]
        except (ValueError, IndexError):
            print("Erreur : coordonnee invalide. Utilisez le format "
                  "lettre+numero (ex: E5).\n")
            continue

        # Verifier que les billes appartiennent au joueur
        billes_invalides = [
            hex_vers_coordonnee(grid, h) for h in hexes
            if h not in grid or grid[h] != joueur
        ]
        if billes_invalides:
            print(f"Erreur : les cases suivantes ne contiennent pas vos "
                  f"billes : {', '.join(billes_invalides)}\n")
            continue

        block = HexBlock(hexes)

        # Tenter d'appliquer le coup (validation via le moteur)
        try:
            # On teste sur une copie pour valider
            copie = grid.deep_copy()
            copie.query.move(block, direction)
        except IllegalMove as e:
            print(f"Coup illegal : {e}\n")
            continue

        return block, direction


# ========================================================================== #
#  Coup de l'IA                                                               #
# ========================================================================== #

def jouer_coup_ia(grid, joueur, profondeur):
    """
    Fait jouer l'IA avec l'algorithme Alpha-Beta.
    Affiche le coup choisi, le temps de calcul et le nombre de noeuds.

    Retourne
    --------
    (HexBlock, direction) — le coup choisi par l'IA.
    """
    couleur = "Noir (B)" if joueur == config.BLACK else "Blanc (W)"
    print(f"L'IA ({couleur}) reflechit (profondeur {profondeur})...")

    # Remise a zero du compteur de noeuds
    alphabeta_edu.compteur_noeuds = 0

    debut = time.time()
    # On passe la couleur du joueur IA comme joueur_max :
    # l'heuristique est evaluee du point de vue de White (True),
    # donc White maximise et Black minimise.
    score, coup = alphabeta_edu.alphabeta_edu(
        grid, profondeur, joueur, -math.inf, math.inf
    )
    duree = time.time() - debut

    noeuds = alphabeta_edu.compteur_noeuds

    if coup == -1:
        print("L'IA n'a trouve aucun coup possible !")
        return None

    block, direction = coup

    # Afficher le coup en coordonnees lisibles
    billes_str = " ".join(hex_vers_coordonnee(grid, h) for h in block)
    dir_str = [nom for nom, d in DIRECTIONS.items() if d == direction][0]

    print(f"L'IA joue : {billes_str} {dir_str}")
    print(f"  Score : {score}")
    print(f"  Noeuds explores : {noeuds}")
    print(f"  Temps : {duree:.2f}s")
    print()

    return block, direction


# ========================================================================== #
#  Boucle de jeu                                                              #
# ========================================================================== #

def boucle_jeu(profondeur, couleur_humain):
    """
    Boucle principale du jeu. Alterne entre les tours du joueur humain
    et ceux de l'IA jusqu'a la victoire.

    Parametres
    ----------
    profondeur     : int — profondeur de recherche pour l'IA.
    couleur_humain : bool — config.BLACK ou config.WHITE.
    """
    # Initialisation du plateau
    positions = config.initialize('standard')
    grid = AbaloneGrid(positions)

    # Le noir commence toujours
    joueur_actuel = config.BLACK

    billes_initiales = {
        config.BLACK: grid.query.marbles(config.BLACK, True),
        config.WHITE: grid.query.marbles(config.WHITE, True),
    }

    tour = 1

    while True:
        # Afficher le plateau
        afficher_plateau(grid)

        # Afficher le score (billes capturees)
        nb_noir = grid.query.marbles(config.BLACK, True)
        nb_blanc = grid.query.marbles(config.WHITE, True)
        captures_noir = billes_initiales[config.BLACK] - nb_noir
        captures_blanc = billes_initiales[config.WHITE] - nb_blanc
        seuil = billes_initiales[config.BLACK] - config.GAME_OVER

        # Barre de captures visuelle
        bar_noir = "X " * captures_noir + "- " * (seuil - captures_noir)
        bar_blanc = "X " * captures_blanc + "- " * (seuil - captures_blanc)

        print(f"    Tour {tour}")
        print(f"    Noir  (B) : {nb_noir} billes | "
              f"Captures par Blanc : [{bar_noir}] {captures_noir}/{seuil}")
        print(f"    Blanc (W) : {nb_blanc} billes | "
              f"Captures par Noir  : [{bar_blanc}] {captures_blanc}/{seuil}")
        print()

        # Determiner si c'est le tour du humain ou de l'IA
        est_humain = (joueur_actuel == couleur_humain)

        if est_humain:
            coup = saisir_coup_humain(grid, joueur_actuel)
        else:
            coup = jouer_coup_ia(grid, joueur_actuel, profondeur)
            if coup is None:
                print("Partie terminee : l'IA ne peut plus jouer.")
                break

        block, direction = coup

        # Appliquer le coup sur le plateau reel
        try:
            grid.move(block, direction)
        except IllegalMove as e:
            print(f"Erreur inattendue : {e}")
            continue

        # Verifier la victoire
        if grid.query.check_win(joueur_actuel):
            afficher_plateau(grid)
            gagnant = "Noir (B)" if joueur_actuel == config.BLACK \
                else "Blanc (W)"
            if est_humain:
                print(f"Felicitations ! Vous ({gagnant}) avez gagne !")
            else:
                print(f"L'IA ({gagnant}) a gagne. Meilleure chance "
                      f"la prochaine fois !")
            break

        # Changer de joueur
        joueur_actuel = not joueur_actuel
        tour += 1


# ========================================================================== #
#  Menu principal                                                             #
# ========================================================================== #

def afficher_regles():
    """Affiche les regles du jeu Abalone."""
    print("""
============================================================
                    REGLES D'ABALONE
============================================================

Objectif :
  Pousser 6 billes adverses hors du plateau (sur 14).

Plateau :
  Grille hexagonale de 61 cases. Chaque joueur commence
  avec 14 billes.

Deplacements :
  - On deplace 1, 2 ou 3 billes alignees par tour.
  - 6 directions : NE, E, SE, SW, W, NW.
  - Deplacement en ligne (inline) : dans l'axe d'alignement.
  - Deplacement lateral (broadside) : perpendiculaire.

Poussee (Sumito) :
  - Vous pouvez pousser les billes adverses si vous etes
    en superiorite numerique dans l'axe de poussee :
    * 2 contre 1
    * 3 contre 1 ou 3 contre 2
  - Les billes poussees hors du plateau sont capturees.

Victoire :
  Le premier joueur a capturer 6 billes adverses gagne.

Saisie des coups :
  Entrez les billes puis la direction.
  Exemples :
    E5 NE        (deplace E5 vers Nord-Est)
    E5 E6 E       (deplace E5-E6 vers Est)
    E5 E6 E7 SE  (deplace E5-E6-E7 vers Sud-Est)
============================================================
""")


def menu_terminal():
    """Menu du mode terminal (nouvelle partie, regles, retour)."""
    while True:
        print()
        print("1. Nouvelle partie")
        print("2. Regles du jeu")
        print("3. Retour")
        print()
        choix = input("Votre choix : ").strip()

        if choix == '1':
            # Choix de la difficulte
            print()
            print("Difficulte :")
            print("  1. Facile   (profondeur 1)")
            print("  2. Moyen    (profondeur 2)")
            print("  3. Difficile (profondeur 3)")
            print()
            diff = input("Votre choix [1-3] : ").strip()
            profondeurs = {'1': 1, '2': 2, '3': 3}
            profondeur = profondeurs.get(diff, 2)

            # Choix de la couleur
            print()
            print("Couleur :")
            print("  1. Noir  (B) — commence en premier")
            print("  2. Blanc (W)")
            print()
            coul = input("Votre choix [1-2] : ").strip()
            if coul == '2':
                couleur_humain = config.WHITE
            else:
                couleur_humain = config.BLACK

            print()
            nom_couleur = "Noir (B)" if couleur_humain == config.BLACK \
                else "Blanc (W)"
            print(f"Vous jouez {nom_couleur}, profondeur {profondeur}.")
            print("C'est parti !")
            boucle_jeu(profondeur, couleur_humain)

        elif choix == '2':
            afficher_regles()

        elif choix == '3':
            break

        else:
            print("Choix invalide, reessayez.")


def main():
    """Menu principal : choix du mode de jeu."""
    print("=" * 56)
    print("           ABALONE — Humain vs IA")
    print("    (Minimax avec elagage Alpha-Beta)")
    print("=" * 56)

    while True:
        print()
        print("Mode de jeu :")
        print("  1. Terminal (ligne de commande)")
        print("  2. Graphique (pygame)")
        print("  3. Quitter")
        print()
        choix = input("Votre choix : ").strip()

        if choix == '1':
            menu_terminal()

        elif choix == '2':
            try:
                from abalone.gui import lancer_gui
            except ImportError:
                print("Erreur : pygame n'est pas installe.")
                print("Installez-le avec : pip install pygame")
                continue
            lancer_gui()

        elif choix == '3':
            print("A bientot !")
            break

        else:
            print("Choix invalide, reessayez.")


if __name__ == '__main__':
    main()
