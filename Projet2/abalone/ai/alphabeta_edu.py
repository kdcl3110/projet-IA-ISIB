"""
Algorithme Minimax avec elagage Alpha-Beta
==============================================================
Ce module implemente l'algorithme Minimax avec elagage Alpha-Beta
pour le jeu Abalone.

Principes :
- Minimax explore l'arbre de jeu en alternant entre un joueur
  maximisant (qui veut le score le plus haut) et un joueur
  minimisant (qui veut le score le plus bas).
- Alpha-Beta permet d'elaguer (couper) les branches de l'arbre
  qui ne peuvent pas influencer la decision finale, ce qui
  accelere considerablement la recherche.
"""

import math

# --------------------------------------------------------------------------- #
# Compteur global de noeuds explores (pour les statistiques)
# --------------------------------------------------------------------------- #
compteur_noeuds = 0


def alphabeta_edu(plateau, profondeur, joueur_max, alpha, beta):
    """
    Algorithme Minimax avec elagage Alpha-Beta.

    Parametres
    ----------
    plateau    : AbaloneGrid — l'etat actuel du plateau de jeu.
    profondeur : int — la profondeur maximale de recherche restante.
    joueur_max : bool — True si c'est au joueur maximisant de jouer,
                        False pour le joueur minimisant.
    alpha      : float — la meilleure valeur garantie pour le maximisant
                         (borne inferieure de la fenetre de recherche).
    beta       : float — la meilleure valeur garantie pour le minimisant
                         (borne superieure de la fenetre de recherche).

    Retourne
    --------
    (score, coup) ou coup est un tuple (block, direction) ou -1.
    """
    global compteur_noeuds

    # ------------------------------------------------------------------ #
    # Condition d'arret 1 : victoire detectee
    # Si le joueur maximisant a deja gagne, on renvoie +infini.
    # Si le joueur minimisant a deja gagne, on renvoie -infini.
    # ------------------------------------------------------------------ #
    if plateau.query.check_win(joueur_max):
        return math.inf if joueur_max else -math.inf, -1

    # ------------------------------------------------------------------ #
    # Condition d'arret 2 : profondeur atteinte
    # ------------------------------------------------------------------ #
    if profondeur == 0:
        return heuristique_edu(plateau, joueur_max), -1

    # ------------------------------------------------------------------ #
    # Initialisation du score selon le type de joueur :
    # - Le maximisant commence a -infini (il cherche a augmenter).
    # - Le minimisant commence a +infini (il cherche a diminuer).
    # ------------------------------------------------------------------ #
    if joueur_max:
        score = -math.inf
    else:
        score = math.inf

    meilleur_coup = -1

    # ------------------------------------------------------------------ #
    # Generation de tous les coups possibles pour le joueur courant.
    # ------------------------------------------------------------------ #
    successeurs = list(plateau.moves(joueur_max))

    # ------------------------------------------------------------------ #
    # Exploration recursive de chaque coup possible
    # ------------------------------------------------------------------ #
    for successeur in successeurs:
        compteur_noeuds += 1

        # On cree une copie du plateau pour simuler le coup
        copie = plateau.deep_copy()
        copie.move(*successeur)

        # Appel recursif : on explore le coup en alternant le joueur
        # et en reduisant la profondeur de 1
        score_fils, _ = alphabeta_edu(copie, profondeur - 1,
                                      not joueur_max, alpha, beta)

        # ---------------------------------------------------------- #
        # Mise a jour du meilleur score et du meilleur coup
        # ---------------------------------------------------------- #
        if joueur_max:
            # Le maximisant garde le score le plus eleve
            if score_fils > score:
                score = score_fils
                meilleur_coup = successeur
            # la meilleure option trouvee pour alpha
            alpha = max(alpha, score_fils)
        else:
            # Le minimisant garde le score le plus bas
            if score_fils < score:
                score = score_fils
                meilleur_coup = successeur
            # la meilleure option trouvee pour beta
            beta = min(beta, score_fils)

        # ---------------------------------------------------------- #
        # Elagage Alpha-Beta
        # Si alpha >= beta, cela signifie que la branche courante
        # ne pourra pas produire un meilleur resultat que ce qui a
        # deja ete trouve
        # ---------------------------------------------------------- #
        if alpha >= beta:
            break

    return score, meilleur_coup


# --------------------------------------------------------------------------- #
# Fonction heuristique — Evaluation d'une position
# --------------------------------------------------------------------------- #

def heuristique_edu(plateau, joueur_max):
    """
    Evalue la position du plateau pour le joueur maximisant.

    L'heuristique combine trois composantes :

    1. **Distance au centre** : les billes proches du centre sont
       plus difficiles a pousser hors du plateau. On calcule la
       distance moyenne au centre pour chaque joueur et on fait
       la difference (un score positif est favorable a Blanc).

    2. **Cohesion** : un groupe de billes connectees peut realiser
       des poussees en superiorite numerique (Sumito). On compte le
       nombre de groupes (populations) separes. Moins il y en a,
       mieux c'est pour le joueur concerne.

    3. **Nombre de billes** (avantage materiel) : perdre une bille
       est l'evenement le plus decisif du jeu. Cette composante est
       ponderee x100 pour dominer les autres criteres quand des
       captures ont lieu.

    Parametres
    ----------
    plateau    : AbaloneGrid — l'etat du plateau.
    joueur_max : bool — non utilise directement ; l'heuristique est
                        toujours evaluee du point de vue de WHITE=True
                        (score positif = avantage pour Blanc).

    Retourne
    --------
    float — le score de la position (positif = avantage Blanc).
    """
    query = plateau.query

    # ----- Composante 1 : Distance au centre -----
    # center_proximity() retourne la distance moyenne des billes au centre
    # (valeur petite = billes proches du centre = bonne position).
    # dist_Noir - dist_Blanc :
    #   > 0 si Blanc est plus proche du centre -> avantage positionnel Blanc
    #   < 0 si Noir  est plus proche du centre -> avantage positionnel Noir
    proximite_centre = (query.center_proximity(False)
                        - query.center_proximity(True))

    # ----- Composante 2 : Cohesion (nombre de groupes) -----
    # Moins de groupes = billes plus unies = meilleures poussees.
    # nb_groupes_Noir - nb_groupes_Blanc :
    #   > 0 si Blanc est plus uni (moins de groupes) -> favorable a Blanc
    #   < 0 si Noir  est plus uni                   -> favorable a Noir
    # Active uniquement si l'ecart de distance au centre depasse 2
    # (un joueur a une avance positionnelle claire sur l'autre).
    cohesion = 0
    if abs(proximite_centre) > 2:
        nb_groupes_noir = len(list(query.populations(False)))
        nb_groupes_blanc = len(list(query.populations(True)))
        cohesion = nb_groupes_noir - nb_groupes_blanc

    # ----- Composante 3 : Nombre de billes (avantage materiel) -----
    # nb_Blanc - nb_Noir, pondere x100 pour primer sur les composantes
    # positionnelles des qu'une capture a eu lieu.
    # Active uniquement si les deux joueurs ont des distances au centre
    # similaires (|ecart| < 1.8 = positions equilibrees) : dans ce cas,
    # aucun n'a d'avantage positionnel clair et c'est le compte de billes
    # qui devient le facteur determinant.
    materiel = 0
    if abs(proximite_centre) < 1.8:
        nb_blanc = query.marbles(True, True)
        nb_noir = query.marbles(False, True)
        materiel = nb_blanc * 100 - nb_noir * 100

    return proximite_centre + cohesion + materiel
