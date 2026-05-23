# Planificateur de tournoi de football — Round Robin

Projet de **programmation par contraintes** (cours IA).
Génère automatiquement le calendrier d'un tournoi round-robin pour 10 équipes belges fictives en utilisant le solveur **CP-SAT** de Google OR-Tools.

---

## Installation

```bash
pip install -r requirements.txt
```

## Lancement

```bash
python main.py
```

Un fichier `tournament_result.json` est créé à la fin avec le calendrier complet.

---

## Structure du projet

```
projet3/
├── main.py           # Point d'entrée — orchestre tout
├── config.py         # Données du problème
├── model.py          # Variables de décision CP-SAT
├── constraints.py    # Contraintes du modèle
├── display.py        # Affichage et export des résultats
└── requirements.txt
```

---

## Description de chaque fichier

### `main.py`
Point d'entrée du programme. Se lit en 30 secondes.

1. Crée le modèle CP-SAT
2. Crée les variables (`create_variables`)
3. Lie les variables entre elles (`link_variables`)
4. Ajoute toutes les contraintes + objectif (`add_all_constraints`)
5. Lance le solveur (timeout 120s, 4 threads)
6. Affiche les résultats (`display_results`)

---

### `config.py`
Toutes les **données du problème**, sans aucune logique.

| Constante | Description |
|---|---|
| `NUM_TEAMS`, `NUM_DAYS`, `MATCHES_PER_DAY` | Dimensions du tournoi (10, 9, 5) |
| `TEAMS` | Dict des 10 équipes avec nom, zone géographique, stade, statut top/bottom |
| `SHARED_STADIUMS` | Paires d'équipes partageant un stade (Bruxelles & Louvain → Stade A) |
| `DERBYS` | 4 rivalités locales (Bruxelles/Anvers, Liège/Charleroi, Gand/Bruges, Namur/Mons) |
| `TOP_TEAMS` / `BOTTOM_TEAMS` | Équipes du top 4 vs reste (pour les droits TV) |
| `STADIUM_UNAVAILABLE` | Stades indisponibles certaines journées (concert, maintenance) |
| `EUROPEAN_OBLIGATIONS` | Journées où une équipe est en compétition européenne |
| `ZONE_DISTANCES` | Distance entre zones géographiques (0 = même zone, 2 = lointain) |
| `ALL_MATCHES` | Liste des 45 matchs possibles (toutes les combinaisons de 2 équipes) |

---

### `model.py`
Définit les **variables de décision** que le solveur va instancier.

#### `TournamentVars` (dataclass)
Regroupe les 5 dictionnaires de variables pour les passer facilement entre fonctions :

| Variable | Type | Signification |
|---|---|---|
| `match_day[(i,j)]` | IntVar [0..8] | Journée où le match (i,j) est joué |
| `home[(i,j)]` | BoolVar | 1 si l'équipe i joue à domicile contre j |
| `match_on_day[(i,j,d)]` | BoolVar | 1 si le match (i,j) se joue à la journée d |
| `home_on_day[(t,d)]` | BoolVar | 1 si l'équipe t joue à domicile à la journée d |
| `away_on_day[(t,d)]` | BoolVar | 1 si l'équipe t joue à l'extérieur à la journée d |

#### `create_variables(model)`
Instancie toutes les variables et retourne un `TournamentVars`.

#### `link_variables(model, v)`
Ajoute les **contraintes de cohérence** entre variables (pas de contraintes métier ici) :
- `match_day[i,j] == d  ⟺  match_on_day[i,j,d] == 1`
- `home_on_day[t,d] == 1  ⟺  t joue exactement un match à domicile ce jour-là`

---

### `constraints.py`
Contient une **fonction par groupe de contraintes**. Toutes prennent `(model, v: TournamentVars)`.

| Fonction | Contraintes | Description |
|---|---|---|
| `add_structure` | C1–C2 | Chaque équipe joue 1 match/journée ; exactement 5 matchs/journée |
| `add_balance` | C3–C6 | Max 2 dom/ext consécutifs ; 4–5 matchs à domicile sur 9 ; ne pas commencer ET finir à l'extérieur |
| `add_stadiums` | C7–C8 | Pas deux équipes du même stade à domicile le même jour ; stades indisponibles |
| `add_derbys` | C9–C10 | Derbys pas la même journée ; derbys ni en J1 ni en J9 |
| `add_tv` | C11–C12 | Max 1 choc au sommet (Top4 vs Top4) par journée ; mi-tournoi ≥ 2 matchs top vs bottom |
| `add_fatigue` | C13–C15 | Après déplacement lointain → domicile le lendemain ; max 3 extérieurs sur 4 journées ; pas toute une zone à l'extérieur simultanément |
| `add_european` | C16 | Équipe en coupe d'Europe → joue à domicile ce jour-là |

#### `add_all_constraints(model, v)`
Appelle toutes les fonctions ci-dessus, puis définit l'**objectif** : minimiser les *breaks* (deux matchs consécutifs du même type dom/ext).

---

### `display.py`
Tout ce qui est **sortie** : affichage console et export JSON.

| Fonction | Description |
|---|---|
| `display_results(solver, status, v)` | Point d'entrée : affiche le statut, délègue aux helpers |
| `_build_calendar(solver, v)` | Construit un dict `{journée -> [(dom, ext), ...]}` à partir des valeurs du solveur |
| `_display_calendar(calendar)` | Affiche le calendrier journée par journée (marque les derbys ⚡ et chocs TV 📺) |
| `_display_stats(solver, v)` | Tableau par équipe : nb matchs dom/ext et nb de breaks |
| `_verify_constraints(solver, v)` | Vérifie et affiche : journée des derbys, conflits de stades, matchs top par journée, séquences D/E |
| `_export_json(solver, status, calendar, v)` | Exporte tout dans `tournament_result.json` |

---

## Contraintes dynamiques

Le projet peut charger un fichier `custom_constraints.json` pour ajouter ou modifier des contraintes sans changer le code source.

- `main.py` charge automatiquement `custom_constraints.json` s'il existe.
- Les jours sont saisis en **1-based** (1 à 9).
- Les équipes sont référencées par **index** ou par **nom**.

Contraintes supportées :

- `stadium_unavailable`
- `european_obligation`
- `force_match_day`
- `forbid_match_day`
- `derby_not_day`
- `derby_same_day`
- `top_match_max`
- `top_match_min`
- `home_count_range`

### Exemple de fichier `custom_constraints.json`

```json
[
  {
    "type": "stadium_unavailable",
    "day": 3,
    "team": "FC Bruxelles"
  },
  {
    "type": "european_obligation",
    "day": 7,
    "team": "Racing Liège"
  },
  {
    "type": "derby_not_day",
    "derby": ["FC Bruxelles", "Union Anvers"],
    "day": 1
  },
  {
    "type": "top_match_max",
    "day": 5,
    "max_matches": 1
  },
  {
    "type": "force_match_day",
    "match": ["Olympique Gand", "Dynamo Bruges"],
    "day": 8
  }
]
```

Pour ajouter ou modifier une contrainte, éditez `custom_constraints.json` puis relancez `python main.py`.

---

## Concepts clés

**Round-robin** : chaque équipe affronte exactement une fois chacune des autres → 10 équipes = 45 matchs, 9 journées.

**Break** : deux matchs consécutifs du même type (deux domiciles ou deux extérieurs de suite). L'objectif du solveur est d'en minimiser le nombre, car ils désavantagent les équipes (fatigue, finances).

**CP-SAT** : solveur de programmation par contraintes de Google. Il explore l'espace des solutions en propageant les contraintes et en cherchant une solution qui satisfait toutes les règles, puis optimise l'objectif.
