# Optimisation du Routage Énergétique dans un Réseau Électrique

## 📋 Description du Projet

Ce projet implémente et compare **5 algorithmes de recherche de chemin** dans le contexte d'un réseau de distribution électrique. L'objectif est de trouver le chemin optimal pour acheminer l'électricité d'une centrale de production vers un consommateur, en minimisant les pertes énergétiques, la saturation des lignes et les transformations de tension.

## 🎯 Objectifs Pédagogiques

- Comprendre les différences entre recherche **aveugle**, **heuristique** et **optimale**
- Implémenter et comparer 5 algorithmes classiques d'IA
- Analyser empiriquement leurs performances sur un problème réaliste
- Visualiser graphiquement les chemins trouvés et les métriques de performance

## 🔌 Modélisation du Réseau Électrique

### Structure du Graphe

**Nœuds** (18 au total):
- **3 Centrales de production** : Nucléaire (400kV), Solaire (220kV), Hydroélectrique (350kV)
- **12 Postes de transformation** : Haute tension → Moyenne tension → Basse tension
- **3 Consommateurs** : Usine industrielle, Zone résidentielle, Hôpital

**Arcs** (37 connexions):
- Lignes électriques avec longueurs variables (30-180 km)
- Capacités différentes (100-1000 MW)
- Charges actuelles variables (créant des saturations)

### Fonction de Coût

Chaque arc a un coût dynamique combinant :

```python
coût(arc) = 0.5 × pertes_Joule + 0.3 × pénalité_saturation + 0.2 × coût_transformation
```

**Composantes** :
1. **Pertes énergétiques** : `longueur × 0.3% × taux_charge`
2. **Pénalité de saturation** : `10 × (taux - 0.8)²` si charge > 80%
3. **Coût de transformation** : `0.02` (2%) si changement de tension

## 🧮 Les 5 Algorithmes Implémentés

### 1️⃣ BFS (Breadth-First Search)
**Catégorie** : Recherche aveugle (non informée)

**Principe** :
- Explore l'arbre couche par couche
- File FIFO : nouveaux chemins ajoutés à la fin
- Ignore complètement les coûts des arcs

**Caractéristiques** :
- ✅ Trouve le chemin avec le **moins de nœuds**
- ❌ Ne trouve **pas** le chemin optimal en coût
- Explore beaucoup de nœuds (exhaustif jusqu'à la profondeur solution)

### 2️⃣ Non-Deterministic Search
**Catégorie** : Recherche aveugle stochastique

**Principe** :
- Ajoute les nouveaux chemins à des **positions aléatoires** dans la file
- Exploration imprévisible et non déterministe

**Caractéristiques** :
- ❌ Aucune garantie de complétude
- ❌ Résultats variables à chaque exécution
- Utile pour comparaison (montre l'importance de la stratégie)

### 3️⃣ Greedy Search
**Catégorie** : Recherche heuristique gloutonne

**Principe** :
- Trie **toute la file** par valeur heuristique à chaque itération
- Étend toujours le nœud qui semble le plus proche de la cible

**Heuristique utilisée** :
```python
h(nœud) = distance_euclidienne × 0.002 + nb_transformations_min × 0.02
```

**Caractéristiques** :
- ⚡ Rapide (explore peu de nœuds)
- ❌ Peut tomber dans des sous-optima locaux
- Fonce vers la cible en ligne droite (peut ignorer les lignes saturées)

### 4️⃣ Hill Climbing
**Catégorie** : Recherche heuristique locale

**Principe** :
- DFS (profondeur d'abord) avec tri heuristique des enfants
- Explore en priorité les directions prometteuses

**Caractéristiques** :
- ⛰️ Peut se bloquer dans des **maxima locaux**
- Mémoire efficace (comme DFS)
- Bon pour problèmes avec peu de détours

### 5️⃣ A* (A-Star)
**Catégorie** : Recherche optimale

**Principe** :
- Uniform Cost + Heuristique admissible + Branch & Bound + Suppression redondante

**Fonction d'évaluation** :
```python
f(nœud) = g(nœud) + h(nœud)
où :
  g(nœud) = coût réel accumulé depuis la source
  h(nœud) = estimation heuristique du coût restant (sous-estimée)
```

**Heuristique admissible** :
```python
h(nœud) = distance × 0.002 + transformations_min × 0.02
# Pertes minimales (0.2% au lieu de 0.3% réels) = sous-estimation
```

**Optimisations** :
- **Branch & Bound** : Arrêt dès que le premier chemin atteint la cible
- **Suppression redondante** : Si deux chemins passent par le même nœud, garder le moins coûteux

**Caractéristiques** :
- ⭐ **Garantit le chemin optimal** (si heuristique admissible)
- Équilibre entre coût accumulé et distance restante
- Plus de calculs qu'un algorithme aveugle, mais explore moins de nœuds

## 📊 Résultats Typiques

### Scénario 1 : Centrale Nucléaire → Usine Industrielle

| Algorithme | Coût | Longueur | Nœuds Explorés | Temps |
|------------|------|----------|----------------|-------|
| **BFS** | 0.2306 | 5 nœuds | 17 | 0.07 ms |
| **Non-Deterministic** | Variable | 5 nœuds | 7-15 | 0.04-0.08 ms |
| **Greedy** | 0.2343 | 5 nœuds | 6 | 0.05 ms |
| **Hill Climbing** | 0.2343 | 5 nœuds | 6 | 0.02 ms |
| **A*** | **0.2343** | 5 nœuds | 6 | 0.05 ms |

**Analyse** :
- BFS trouve un chemin différent (moins de nœuds mais pas optimal en coût)
- Greedy, Hill Climbing et A* convergent vers le même chemin optimal
- A* est **garanti optimal** grâce à l'heuristique admissible

### Scénario 2 : Centrale Solaire → Hôpital

Les résultats varient selon les saturations de lignes et montrent clairement les différences entre algorithmes.

## 🚀 Installation et Utilisation

### Prérequis

```bash
pip install matplotlib networkx numpy
```

### Structure des Fichiers

```
projet/
├── electric_network.py    # Définition du graphe et du réseau
├── algorithms.py          # Implémentation des 5 algorithmes
├── visualisation.py       # Visualisation graphique
├── main.py               # Programme principal interactif
└── README.md             # Cette documentation
```

### Lancement

```bash
python main.py
```

### Menu Interactif

```
1. Visualiser le réseau électrique complet
2. Comparer tous les algorithmes (Centrale Nucléaire → Usine)
3. Comparer tous les algorithmes (Centrale Solaire → Hôpital)
4. Comparer tous les algorithmes (Centrale Hydro → Ville)
5. Tester un scénario personnalisé
6. Analyse détaillée d'un algorithme spécifique
7. Quitter
```

### Utilisation Programmatique

```python
from electric_network import creer_reseau_complexe
from algorithms import comparer_algorithmes
from visualisation import VisualisateurReseau

# Créer le réseau
reseau = creer_reseau_complexe()

# Choisir source et cible
source = reseau.get_noeud_by_id("C1_Nuclear")
cible = reseau.get_noeud_by_id("CONS_Factory")

# Comparer les algorithmes
resultats = comparer_algorithmes(reseau, source, cible)

# Visualiser
viz = VisualisateurReseau(reseau)
fig = viz.visualiser_comparaison(resultats)
plt.show()
```

## 📈 Visualisations Générées

Le projet génère 4 types de visualisations :

1. **Réseau de base** : Vue d'ensemble du réseau électrique
   - Nœuds colorés par type (centrale/poste/consommateur)
   - Arcs colorés selon saturation (gris/orange/rouge)

2. **Comparaison des chemins** : Tous les chemins superposés
   - Une couleur par algorithme
   - Chemins tracés sur le réseau complet

3. **Tableau comparatif** : Métriques de performance
   - Graphique en barres : Coût par algorithme
   - Graphique double : Nœuds explorés vs Temps d'exécution

4. **Analyse détaillée** : Vue complète
   - Réseau avec tous les chemins
   - Graphiques comparatifs en bas

## 🎓 Points Clés à Retenir

### Pourquoi A* est Optimal ?

1. **Heuristique admissible** : Sous-estime toujours le coût restant
   - Distance × 0.2% < coût réel (pertes réelles = 0.3%)
   - Garantit : `f(nœud) ≤ coût_réel_total`

2. **Branch & Bound** : Arrêt dès que cible atteinte
   - Si un chemin atteint la cible en tête de file
   - Alors c'est forcément l'optimal (car file triée par f)

3. **Suppression redondante** : Élimine les sous-optima
   - Garde toujours le meilleur chemin vers chaque nœud

### Quand Utiliser Chaque Algorithme ?

| Contexte | Algorithme Recommandé |
|----------|----------------------|
| **Chemin le plus court (nb nœuds)** | BFS |
| **Exploration rapide sans garantie** | Greedy, Hill Climbing |
| **Chemin optimal garanti** | **A*** |
| **Ressources mémoire limitées** | Hill Climbing, DFS |
| **Besoin de diversité de solutions** | Non-Deterministic (+ relancer) |

## 🔬 Extensions Possibles

1. **Coûts dynamiques** : Simuler des pannes de lignes en temps réel
2. **Multi-objectifs** : Optimiser coût ET fiabilité
3. **Flux multi-sources** : Plusieurs centrales vers plusieurs consommateurs
4. **Apprentissage** : Ajuster les poids α, β, γ par ML
5. **Contraintes temporelles** : Acheminement sous délai maximum

## 📚 Références Théoriques

- **BFS/DFS** : Algorithmes classiques de parcours de graphe
- **A*** : Hart, Nilsson & Raphael (1968) - "A Formal Basis for the Heuristic Determination of Minimum Cost Paths"
- **Hill Climbing** : Recherche locale, algorithmes d'optimisation
- **Heuristiques admissibles** : Condition pour garantir l'optimalité de A*

## 👨‍💻 Auteur

Projet réalisé dans le cadre d'un cours d'Intelligence Artificielle sur les algorithmes de recherche.

## 📄 Licence

Projet académique - Libre d'utilisation pour l'apprentissage.

---

**Note** : Ce projet est conçu à des fins pédagogiques. Pour des applications réelles de gestion de réseau électrique, des modèles bien plus sophistiqués (optimisation de flux, contraintes de stabilité, etc.) seraient nécessaires.