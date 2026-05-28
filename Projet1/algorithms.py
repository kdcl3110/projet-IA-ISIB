"""
Implémentation des 5 algorithmes de recherche de chemin
"""

from electric_network import Noeud, Arc, Graphe
from typing import List, Tuple, Optional, Set
from collections import deque
import random
import time


class ResultatRecherche:
    """Classe pour stocker les résultats d'une recherche"""
    def __init__(self, algorithme: str):
        self.algorithme = algorithme
        self.chemin: Optional[List[Noeud]] = None
        self.cout: float = 0.0
        self.noeuds_explores: List[Noeud] = []
        self.temps_execution: float = 0.0
        self.succes: bool = False
    
    def __repr__(self):
        if self.succes:
            return (f"{self.algorithme}: Chemin trouvé avec {len(self.chemin)} nœuds, "
                   f"coût={self.cout:.4f}, {len(self.noeuds_explores)} nœuds explorés, "
                   f"temps={self.temps_execution*1000:.2f}ms")
        else:
            return f"{self.algorithme}: Aucun chemin trouvé"


def bfs(graphe: Graphe, source: Noeud, cible: Noeud) -> ResultatRecherche:
    """
    Breadth-First Search (Recherche en largeur)

    Algorithme de recherche à l'aveugle.
    Explore l'arbre couche par couche.
    Ignore les coûts, trouve le chemin avec le moins de nœuds.
    """
    resultat = ResultatRecherche("BFS")
    debut = time.time()

    file = deque([[source]])

    # WHILE QUEUE is not empty AND goal is not reached
    while file:
        # Remove the first path from the QUEUE
        chemin = file.popleft()
        noeud_actuel = chemin[-1]

        resultat.noeuds_explores.append(noeud_actuel)

        # Goal reached?
        if noeud_actuel == cible:
            resultat.chemin = chemin
            resultat.cout = graphe.cout_chemin(chemin)
            resultat.succes = True
            resultat.temps_execution = time.time() - debut
            return resultat

        # Create new paths (to all children)
        for voisin, arc in graphe.voisins(noeud_actuel):
            # Reject the new paths with loops
            if voisin not in chemin:
                file.append(chemin + [voisin])

    resultat.temps_execution = time.time() - debut
    return resultat


def non_deterministic_search(graphe: Graphe, source: Noeud, cible: Noeud, 
                             max_iterations: int = 10000) -> ResultatRecherche:
    """
    Non-Deterministic Search (Recherche non déterministe)
    
    DIFFÉRENCE CLÉ : Ajoute les nouveaux chemins à des POSITIONS ALÉATOIRES.
    L'ordre d'exploration devient imprévisible et varie à chaque exécution.
    
    """
    resultat = ResultatRecherche("Non-Deterministic")
    debut = time.time()
    
    # 1. QUEUE (FILE) <-- path only containing the root
    file = [[source]]
    iterations = 0
    
    # 2. WHILE QUEUE (FILE) is not empty AND goal is not reached
    while file and iterations < max_iterations:
        iterations += 1
        
        # DO remove the first path from the QUEUE (FILE)
        chemin = file.pop(0)
        noeud_actuel = chemin[-1]
        
        resultat.noeuds_explores.append(noeud_actuel)
        
        # Check if goal is reached
        if noeud_actuel == cible:
            resultat.chemin = chemin
            resultat.cout = graphe.cout_chemin(chemin)
            resultat.succes = True
            resultat.temps_execution = time.time() - debut
            return resultat
        
        # create new paths (to all children)
        for voisin, arc in graphe.voisins(noeud_actuel):
            # reject the new paths with loops
            if voisin not in chemin:
                nouveau_chemin = chemin + [voisin]
                
                # add the new paths in RANDOM places in QUEUE (FILE) ← CLÉ !
                position = random.randint(0, len(file))
                file.insert(position, nouveau_chemin)
    
    # 3. IF goal reached THEN success; ELSE failure
    resultat.temps_execution = time.time() - debut
    return resultat

def greedy_search(graphe: Graphe, source: Noeud, cible: Noeud) -> ResultatRecherche:
    """
    Greedy Search + Branch & Bound

    Trie la file par heuristique h(n) (stratégie Greedy classique),
    mais avec Branch & Bound :
    - On traque le coût accumulé g(n) de chaque chemin
    - On maintient une borne supérieure
    - On ÉLAGUE tout chemin dont g(n) >= borne
    - On continue après la première solution pour chercher mieux

    Sans B&B, Greedy fonce vers la cible et s'arrête au premier chemin trouvé.
    Avec B&B, Greedy peut découvrir un chemin moins cher en explorant davantage.
    """
    resultat = ResultatRecherche("Greedy")
    debut = time.time()

    # File de chemins avec coût accumulé : (chemin, g)
    file = [([source], 0.0)]
    visites = {source}

    # Branch & Bound : borne supérieure
    borne = float('inf')

    while file:
        # Greedy : trier par heuristique h(n) uniquement
        file.sort(key=lambda item: graphe.heuristique_admissible(item[0][-1], cible))

        chemin, cout_accumule = file.pop(0)
        noeud_actuel = chemin[-1]

        # B&B : élaguer si coût partiel >= borne
        if cout_accumule >= borne:
            continue

        resultat.noeuds_explores.append(noeud_actuel)

        # But atteint ? Mettre à jour la borne si meilleur
        if noeud_actuel == cible:
            if cout_accumule < borne:
                borne = cout_accumule
                resultat.chemin = chemin
                resultat.cout = cout_accumule
                resultat.succes = True
            continue

        # Explorer les voisins
        for voisin, arc in graphe.voisins(noeud_actuel):
            if voisin not in chemin and voisin not in visites:
                nouveau_cout = cout_accumule + arc.cout()
                if nouveau_cout < borne:
                    file.append((chemin + [voisin], nouveau_cout))
                    visites.add(voisin)

    resultat.temps_execution = time.time() - debut
    return resultat


def hill_climbing(graphe: Graphe, source: Noeud, cible: Noeud) -> ResultatRecherche:
    """
    Hill Climbing Search + Branch & Bound

    DFS avec tri des enfants par heuristique (stratégie Hill Climbing classique),
    mais avec Branch & Bound :
    - On traque le coût accumulé g(n) de chaque chemin
    - On maintient une borne supérieure
    - On ÉLAGUE tout chemin dont g(n) >= borne
    - On continue après la première solution pour chercher mieux

    Sans B&B, Hill Climbing fonce en profondeur et peut se bloquer
    dans un chemin coûteux. Avec B&B, il peut revenir en arrière
    et explorer d'autres branches quand le coût dépasse la borne.
    """
    resultat = ResultatRecherche("Hill Climbing")
    debut = time.time()

    # Pile LIFO avec coût accumulé : (chemin, g)
    pile = [([source], 0.0)]
    visites = {source}

    # Branch & Bound : borne supérieure
    borne = float('inf')

    while pile:
        chemin, cout_accumule = pile.pop(0)
        noeud_actuel = chemin[-1]

        # B&B : élaguer si coût partiel >= borne
        if cout_accumule >= borne:
            continue

        resultat.noeuds_explores.append(noeud_actuel)

        # But atteint ? Mettre à jour la borne si meilleur
        if noeud_actuel == cible:
            if cout_accumule < borne:
                borne = cout_accumule
                resultat.chemin = chemin
                resultat.cout = cout_accumule
                resultat.succes = True
            continue

        # Explorer les voisins et les trier par heuristique
        nouveaux_chemins = []
        for voisin, arc in graphe.voisins(noeud_actuel):
            if voisin not in chemin and voisin not in visites:
                nouveau_cout = cout_accumule + arc.cout()
                if nouveau_cout < borne:
                    nouveaux_chemins.append((chemin + [voisin], nouveau_cout))
                    visites.add(voisin)

        # Trier par heuristique (meilleur en premier), ajouter au DÉBUT (DFS)
        nouveaux_chemins.sort(key=lambda item: graphe.heuristique_admissible(item[0][-1], cible))
        pile = nouveaux_chemins + pile

    resultat.temps_execution = time.time() - debut
    return resultat


def a_star(graphe: Graphe, source: Noeud, cible: Noeud) -> ResultatRecherche:
    """
    A* Search (Recherche optimale)
    
    Uniform Cost + Heuristique admissible + Branch & Bound + Suppression des chemins redondants
    
    f(nœud) = g(nœud) + h(nœud)
    où :
    - g(nœud) = coût réel accumulé depuis la source
    - h(nœud) = estimation heuristique du coût restant (admissible)
    
    Garantit le chemin optimal si l'heuristique est admissible.
    """
    resultat = ResultatRecherche("A*")
    debut = time.time()
    
    # File de chemins avec leurs coûts
    # Format : (chemin, cout_accumule)
    file = [([source], 0.0)]
    
    # Pour la suppression des chemins redondants
    # meilleur_cout[noeud] = meilleur coût pour atteindre ce nœud
    meilleur_cout = {source: 0.0}
    
    while file:
        # Trier par f(n) = g(n) + h(n)
        file.sort(key=lambda item: item[1] + graphe.heuristique_admissible(item[0][-1], cible))
        
        chemin, cout_accumule = file.pop(0)
        noeud_actuel = chemin[-1]
        
        resultat.noeuds_explores.append(noeud_actuel)
        
        # Branch & Bound : Si le premier chemin atteint la cible, c'est l'optimal
        if noeud_actuel == cible:
            resultat.chemin = chemin
            resultat.cout = cout_accumule
            resultat.succes = True
            resultat.temps_execution = time.time() - debut
            return resultat
        
        # Explorer les voisins
        for voisin, arc in graphe.voisins(noeud_actuel):
            # Éviter les boucles
            if voisin in chemin:
                continue
            
            nouveau_chemin = chemin + [voisin]
            nouveau_cout = cout_accumule + arc.cout()
            
            # Suppression des chemins redondants
            # Si on a déjà un meilleur chemin vers ce voisin, ignorer
            if voisin in meilleur_cout and nouveau_cout >= meilleur_cout[voisin]:
                continue
            
            # Sinon, c'est le meilleur chemin connu vers ce voisin
            meilleur_cout[voisin] = nouveau_cout
            file.append((nouveau_chemin, nouveau_cout))
    
    resultat.temps_execution = time.time() - debut
    return resultat


def comparer_algorithmes(graphe: Graphe, source: Noeud, cible: Noeud) -> List[ResultatRecherche]:
    """
    Execute tous les algorithmes et retourne les résultats
    """
    print(f"\n{'='*80}")
    print(f"Recherche de chemin : {source.id} → {cible.id}")
    print(f"{'='*80}\n")
    
    resultats = []
    
    # 1. BFS
    print("=============== Exécution de BFS...")
    res_bfs = bfs(graphe, source, cible)
    resultats.append(res_bfs)
    print(f"   {res_bfs}")
    
    # 2. Non-Deterministic
    print("\n============= Exécution de Non-Deterministic Search...")
    res_nd = non_deterministic_search(graphe, source, cible)
    resultats.append(res_nd)
    print(f"   {res_nd}")
    
    # 3. Greedy
    print("\n============= Exécution de Greedy Search...")
    res_greedy = greedy_search(graphe, source, cible)
    resultats.append(res_greedy)
    print(f"   {res_greedy}")
    
    # 4. Hill Climbing
    print("\n=============  Exécution de Hill Climbing...")
    res_hc = hill_climbing(graphe, source, cible)
    resultats.append(res_hc)
    print(f"   {res_hc}")
    
    # 5. A*
    print("\n============== Exécution de A*...")
    res_astar = a_star(graphe, source, cible)
    resultats.append(res_astar)
    print(f"   {res_astar}")
    
    # Tableau comparatif
    print(f"\n{'='*80}")
    print("TABLEAU COMPARATIF")
    print(f"{'='*80}")
    print(f"{'Algorithme':<20} {'Coût':<12} {'Longueur':<10} {'Explorés':<10} {'Temps (ms)':<12}")
    print(f"{'-'*80}")
    
    for res in resultats:
        if res.succes:
            longueur = len(res.chemin)
            cout = f"{res.cout:.4f}"
            explores = len(res.noeuds_explores)
            temps = f"{res.temps_execution*1000:.2f}"
        else:
            longueur = "N/A"
            cout = "N/A"
            explores = len(res.noeuds_explores)
            temps = f"{res.temps_execution*1000:.2f}"
        
        print(f"{res.algorithme:<20} {cout:<12} {longueur:<10} {explores:<10} {temps:<12}")
    
    # Trouver l'optimal (A*)
    cout_optimal = res_astar.cout if res_astar.succes else float('inf')
    
    print(f"\n{'='*80}")
    print("ANALYSE")
    print(f"{'='*80}")
    
    for res in resultats:
        if res.succes and res.algorithme != "A*":
            ecart = ((res.cout - cout_optimal) / cout_optimal) * 100
            print(f"{res.algorithme}: Écart avec optimal = {ecart:+.2f}%")
    
    return resultats


if __name__ == "__main__":
    from electric_network import creer_reseau_complexe

    reseau = creer_reseau_complexe()

    # Test : traversée complète du réseau (coin nord-ouest → coin sud-est)
    source = reseau.get_noeud_by_id("C1_Nuclear")
    cible = reseau.get_noeud_by_id("CONS_DataCenter")

    print(f"Reseau : {len(reseau.noeuds)} noeuds, {len(reseau.arcs)} arcs")
    print(f"Trajet : {source.id} -> {cible.id}\n")

    resultats = comparer_algorithmes(reseau, source, cible)