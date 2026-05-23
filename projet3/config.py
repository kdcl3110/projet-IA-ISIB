from itertools import combinations

NUM_TEAMS = 10
NUM_DAYS = 9
MATCHES_PER_DAY = 5
SLOTS = ["14h00", "17h00", "21h00"]

TEAMS = {
    0: {"name": "FC Bruxelles",      "zone": "nord",  "stadium": "Stade A", "top": True},
    1: {"name": "Racing Liège",      "zone": "est",   "stadium": "Stade B", "top": True},
    2: {"name": "Union Anvers",      "zone": "nord",  "stadium": "Stade C", "top": True},
    3: {"name": "Sporting Charleroi","zone": "sud",   "stadium": "Stade D", "top": True},
    4: {"name": "Olympique Gand",    "zone": "nord",  "stadium": "Stade E", "top": False},
    5: {"name": "Étoile Namur",      "zone": "sud",   "stadium": "Stade F", "top": False},
    6: {"name": "Dynamo Bruges",     "zone": "ouest", "stadium": "Stade G", "top": False},
    7: {"name": "Atletico Mons",     "zone": "sud",   "stadium": "Stade H", "top": False},
    8: {"name": "FC Louvain",        "zone": "est",   "stadium": "Stade A", "top": False},
    9: {"name": "Réal Ostende",      "zone": "ouest", "stadium": "Stade I", "top": False},
}

SHARED_STADIUMS = [(0, 8)]
DERBYS = [(0, 2), (1, 3), (4, 6), (5, 7)]
TOP_TEAMS    = [i for i, t in TEAMS.items() if     t["top"]]
BOTTOM_TEAMS = [i for i, t in TEAMS.items() if not t["top"]]

STADIUM_UNAVAILABLE  = [(2, 0), (2, 8), (5, 6)]
EUROPEAN_OBLIGATIONS = [(3, 0), (6, 1)]

ZONE_DISTANCES = {
    ("nord",  "nord"):  0, ("nord",  "est"):  1, ("nord",  "sud"):  2, ("nord",  "ouest"): 1,
    ("est",   "nord"):  1, ("est",   "est"):  0, ("est",   "sud"):  1, ("est",   "ouest"): 2,
    ("sud",   "nord"):  2, ("sud",   "est"):  1, ("sud",   "sud"):  0, ("sud",   "ouest"): 1,
    ("ouest", "nord"):  1, ("ouest", "est"):  2, ("ouest", "sud"):  1, ("ouest", "ouest"): 0,
}
FAR_DISTANCE_THRESHOLD = 2

ALL_MATCHES = list(combinations(range(NUM_TEAMS), 2))
assert len(ALL_MATCHES) == 45
CUSTOM_CONSTRAINTS_FILE = "custom_constraints.json"

# Tunable constraint parameters — can be overridden at runtime via
# {"type": "set_param", "param": "<key>", "value": <int>} in custom_constraints.json
CONSTRAINT_PARAMS = {
    "MAX_CONSEC_SAME_SIDE": 2,   # C3-C4: max consecutive home (or away) games
    "MIN_HOME_TOTAL":       4,   # C5: minimum home games per team over the season
    "MAX_HOME_TOTAL":       5,   # C5: maximum home games per team over the season
    "MAX_AWAY_IN_4_DAYS":   3,   # C14: max away games in any window of 4 consecutive days
}
