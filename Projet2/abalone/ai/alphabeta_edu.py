"""
Algorithme Minimax avec elagage Alpha-Beta — Version educative
==============================================================
Ce module implemente l'algorithme Minimax avec elagage Alpha-Beta
pour le jeu Abalone. Chaque etape est commentee en francais pour
faciliter la comprehension de l'algorithme.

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
    # On evalue la position avec la fonction heuristique.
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
    # Chaque successeur est un tuple (block, direction).
    # ------------------------------------------------------------------ #
    successeurs = list(plateau.moves(joueur_max))

    # ------------------------------------------------------------------ #
    # Exploration recursive de chaque coup possible
    # ------------------------------------------------------------------ #
    for successeur in successeurs:
        # On incremente le compteur de noeuds explores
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
            # Mise a jour de alpha : la meilleure option trouvee
            # jusqu'ici pour le maximisant
            alpha = max(alpha, score_fils)
        else:
            # Le minimisant garde le score le plus bas
            if score_fils < score:
                score = score_fils
                meilleur_coup = successeur
            # Mise a jour de beta : la meilleure option trouvee
            # jusqu'ici pour le minimisant
            beta = min(beta, score_fils)

        # ---------------------------------------------------------- #
        # Elagage Alpha-Beta
        # Si alpha >= beta, cela signifie que la branche courante
        # ne pourra pas produire un meilleur resultat que ce qui a
        # deja ete trouve. On peut donc couper (elaguer) cette
        # branche et economiser du temps de calcul.
        # ---------------------------------------------------------- #
        if alpha >= beta:
            break  # Coupure ! On arrete d'explorer les freres

    return score, meilleur_coup


# --------------------------------------------------------------------------- #
# Fonction heuristique — Evaluation d'une position
# --------------------------------------------------------------------------- #

def heuristique_edu(plateau, joueur_max):
    """
    Evalue la position du plateau pour le joueur maximisant.

    L'heuristique combine trois composantes :

    1. **Proximite du centre** : les billes proches du centre sont
       plus difficiles a pousser hors du plateau. On calcule la
       distance moyenne au centre pour chaque joueur et on fait
       la difference (une valeur negative est bonne pour le noir).

    2. **Cohesion** : un groupe de billes connectees est plus
       fort qu'un groupe disperse. On compte le nombre de groupes
       (populations) separees pour chaque joueur. Moins il y a de
       groupes, mieux c'est.

    3. **Nombre de billes** (avantage materiel) : perdre des billes
       est tres penalisant. Cette composante est ponderee x100
       pour dominer les autres criteres quand des captures ont lieu.

    Parametres
    ----------
    plateau    : AbaloneGrid — l'etat du plateau.
    joueur_max : bool — le joueur pour lequel on evalue (non utilise
                        directement car l'heuristique est symetrique ;
                        elle est calculee du point de vue de BLACK=False).

    Retourne
    --------
    float — le score de la position.
    """
    query = plateau.query

    # ----- Composante 1 : Proximite du centre -----
    # On calcule la distance moyenne des billes de chaque joueur au centre.
    # Un joueur dont les billes sont plus proches du centre a l'avantage.
    # On fait la difference : si le noir (False) est plus proche, la valeur
    # est positive (favorable au noir qui est le maximisant par convention).
    proximite_centre = (query.center_proximity(False)
                        - query.center_proximity(True))

    # ----- Composante 2 : Cohesion (nombre de groupes) -----
    # On compte le nombre de « populations » (groupes de billes connectees).
    # Moins il y a de groupes, plus les billes sont unies.
    # On n'active cette composante que si la proximite du centre
    # est suffisamment desequilibree (seuil > 2).
    cohesion = 0
    if abs(proximite_centre) > 2:
        nb_groupes_noir = len(list(query.populations(False)))
        nb_groupes_blanc = len(list(query.populations(True)))
        cohesion = nb_groupes_noir - nb_groupes_blanc

    # ----- Composante 3 : Nombre de billes (avantage materiel) -----
    # On compare le nombre de billes restantes. Cette composante
    # est ponderee par 100 car perdre une bille est tres penalisant.
    # On n'active cette composante que si les billes sont proches du
    # centre (seuil < 1.8), car c'est dans ces situations que les
    # captures sont les plus probables.
    materiel = 0
    if abs(proximite_centre) < 1.8:
        nb_blanc = query.marbles(True, True)
        nb_noir = query.marbles(False, True)
        materiel = nb_blanc * 100 - nb_noir * 100

    # Score final : somme des trois composantes
    return proximite_centre + cohesion + materiel
