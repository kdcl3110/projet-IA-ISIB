from itertools import combinations
from config import (
    NUM_TEAMS, NUM_DAYS, ALL_MATCHES, MATCHES_PER_DAY,
    TEAMS, SHARED_STADIUMS, DERBYS, TOP_TEAMS, BOTTOM_TEAMS,
    STADIUM_UNAVAILABLE, EUROPEAN_OBLIGATIONS,
    ZONE_DISTANCES, FAR_DISTANCE_THRESHOLD, CONSTRAINT_PARAMS,
)
from model import TournamentVars


def add_structure(model, v: TournamentVars):
    # C1: chaque équipe joue exactement 1 match par journée
    for t in range(NUM_TEAMS):
        for d in range(NUM_DAYS):
            model.Add(sum(v.match_on_day[i, j, d] for (i, j) in ALL_MATCHES if i == t or j == t) == 1)
    
    # C2: exactement 5 matchs par journée
    for d in range(NUM_DAYS):
        model.Add(sum(v.match_on_day[i, j, d] for (i, j) in ALL_MATCHES) == MATCHES_PER_DAY)


def add_balance(model, v: TournamentVars):
    """
    C3-C6: équilibre domicile/extérieur.
    Pas plus de 2 matchs consécutifs du même côté
    Entre 4 et 5 matchs à domicile par équipe
    """
    for t in range(NUM_TEAMS):
        for d in range(NUM_DAYS - 2):                                 
            # C3 : pas plus de 2 matchs à domicile consécutifs
            model.Add(sum(v.home_on_day[t, d + k] for k in range(3)) <= CONSTRAINT_PARAMS["MAX_CONSEC_SAME_SIDE"])
                  
            # C4 : pas plus de 2 matchs à l'extérieur consécutifs
            model.Add(sum(v.away_on_day[t, d + k] for k in range(3)) <= CONSTRAINT_PARAMS["MAX_CONSEC_SAME_SIDE"])
        
        # C5: entre 4 et 5 matchs à domicile par équipe
        total_home = sum(v.home_on_day[t, d] for d in range(NUM_DAYS))
        model.Add(total_home >= CONSTRAINT_PARAMS["MIN_HOME_TOTAL"])  
        model.Add(total_home <= CONSTRAINT_PARAMS["MAX_HOME_TOTAL"])

        # C6: pas d'équipe à l'extérieur à la fois lors de la 1ère et de la dernière journée
        model.Add(v.home_on_day[t, 0] + v.home_on_day[t, NUM_DAYS - 1] >= 1)


def add_stadiums(model, v: TournamentVars):
    """C7-C8: stades partagés et indisponibilités."""
    # C7: stades partagés => pas les 2 équipes à domicile le même jour
    for (t1, t2) in SHARED_STADIUMS:
        for d in range(NUM_DAYS):
            model.Add(v.home_on_day[t1, d] + v.home_on_day[t2, d] <= 1) 

   # C8: indisponibilités de stade => équipe concernée à l'extérieur ce jour-là
    for (d, t) in STADIUM_UNAVAILABLE:
        model.Add(v.home_on_day[t, d] == 0)


def add_derbys(model, v: TournamentVars):
    """C9-C10: derbys séparés et hors 1ère/dernière journée."""
    derby_keys = [(min(a, b), max(a, b)) for (a, b) in DERBYS]
    
    # C9: les derbys ne peuvent pas être joués le même jour
    for k1, k2 in combinations(derby_keys, 2):                        
        model.Add(v.match_day[k1] != v.match_day[k2])
    
    # C10: les derbys ne peuvent pas être joués lors de la 1ère ou de la dernière journée
    for k in derby_keys:
        model.Add(v.match_day[k] != 0)
        model.Add(v.match_day[k] != NUM_DAYS - 1)


def add_tv(model, v: TournamentVars):
    """C11-C12: contraintes TV (chocs au sommet, mi-tournoi)."""
    top_matches = [(i, j) for (i, j) in ALL_MATCHES if i in TOP_TEAMS and j in TOP_TEAMS]
    # C11: max 1 match top vs top par journée
    for d in range(NUM_DAYS):
        model.Add(sum(v.match_on_day[i, j, d] for (i, j) in top_matches) <= 1) 
    
    # C12: au moins 2 matchs top vs bottom à la journée 5
    top5 = TOP_TEAMS + [4]
    cross = [(i, j) for (i, j) in ALL_MATCHES
             if (i in top5 and j in BOTTOM_TEAMS and j != 4) or
                (j in top5 and i in BOTTOM_TEAMS and i != 4)]
    model.Add(sum(v.match_on_day[i, j, 4] for (i, j) in cross) >= 2)


def add_fatigue(model, v: TournamentVars):
    """C13-C15: déplacements lointains, série extérieure, zones."""
    # C13: après déplacement lointain => domicile le lendemain
    for t in range(NUM_TEAMS):
        for d in range(NUM_DAYS - 1):
            for (i, j) in ALL_MATCHES:
                if i == t:
                    opponent, is_away = j, v.home[i, j].Not()
                elif j == t:
                    opponent, is_away = i, v.home[i, j]
                else:
                    continue
                dist = ZONE_DISTANCES.get((TEAMS[t]["zone"], TEAMS[opponent]["zone"]), 0)
                if dist >= FAR_DISTANCE_THRESHOLD:
                    mk = (min(t, opponent), max(t, opponent))
                    far = model.NewBoolVar(f"far_{t}_{opponent}_{d}")
                    model.AddBoolAnd([v.match_on_day[mk[0], mk[1], d], is_away]).OnlyEnforceIf(far)
                    model.AddBoolOr([v.match_on_day[mk[0], mk[1], d].Not(), is_away.Not()]).OnlyEnforceIf(far.Not())
                    model.Add(v.home_on_day[t, d + 1] == 1).OnlyEnforceIf(far)

    # c14: pas plus de 3 matchs à l'extérieur sur 4 jours consécutifs
    for t in range(NUM_TEAMS):
        for d in range(NUM_DAYS - 3):
            model.Add(sum(v.away_on_day[t, d + k] for k in range(4)) <= CONSTRAINT_PARAMS["MAX_AWAY_IN_4_DAYS"])

    # C15: dans chaque zone, pas toutes les équipes à l'extérieur la même journée
    zones: dict = {}
    for t, info in TEAMS.items():
        zones.setdefault(info["zone"], []).append(t)
    for teams_in_zone in zones.values():
        if len(teams_in_zone) >= 2:
            for d in range(NUM_DAYS):
                model.Add(sum(v.away_on_day[t, d] for t in teams_in_zone) <= len(teams_in_zone) - 1)


def add_european(model, v: TournamentVars):
    """C16: obligations européennes (matchs à domicile)."""
    for (d, t) in EUROPEAN_OBLIGATIONS:
        model.Add(v.home_on_day[t, d] == 1)


def _day_index(day: int) -> int:
    if not isinstance(day, int):
        raise ValueError("Le champ 'day' doit être un entier entre 1 et NUM_DAYS.")
    if day < 1 or day > NUM_DAYS:
        raise ValueError(f"Jour invalide : {day}. Doit être entre 1 et {NUM_DAYS}.")
    return day - 1


def _resolve_team(team):
    if isinstance(team, int):
        return team
    if isinstance(team, str):
        for idx, info in TEAMS.items():
            if info["name"].lower() == team.lower():
                return idx
    raise ValueError(f"Équipe inconnue : {team}")


def _normalize_match(match):
    if not isinstance(match, (list, tuple)) or len(match) != 2:
        raise ValueError("Le champ 'match' doit contenir deux équipes.")
    t1 = _resolve_team(match[0])
    t2 = _resolve_team(match[1])
    mk = (min(t1, t2), max(t1, t2))
    if mk not in ALL_MATCHES:
        raise ValueError(f"Match inconnu : {match}")
    return mk


def add_custom_constraints(model, v: TournamentVars, constraints: list):
    for constraint in constraints:
        ctype = constraint.get("type")
        if ctype == "stadium_unavailable":
            d = _day_index(constraint["day"])
            t = _resolve_team(constraint["team"])
            model.Add(v.home_on_day[t, d] == 0)

        elif ctype == "european_obligation":
            d = _day_index(constraint["day"])
            t = _resolve_team(constraint["team"])
            model.Add(v.home_on_day[t, d] == 1)

        elif ctype == "force_match_day":
            d = _day_index(constraint["day"])
            mk = _normalize_match(constraint["match"])
            model.Add(v.match_on_day[mk[0], mk[1], d] == 1)

        elif ctype == "forbid_match_day":
            d = _day_index(constraint["day"])
            mk = _normalize_match(constraint["match"])
            model.Add(v.match_on_day[mk[0], mk[1], d] == 0)

        elif ctype == "derby_not_day":
            d = _day_index(constraint["day"])
            mk = _normalize_match(constraint["derby"])
            model.Add(v.match_on_day[mk[0], mk[1], d] == 0)

        elif ctype == "derby_same_day":
            d = _day_index(constraint["day"])
            mk = _normalize_match(constraint["derby"])
            model.Add(v.match_on_day[mk[0], mk[1], d] == 1)

        elif ctype == "top_match_max":
            d = _day_index(constraint["day"])
            max_matches = constraint["max_matches"]
            top_matches = [(i, j) for (i, j) in ALL_MATCHES if i in TOP_TEAMS and j in TOP_TEAMS]
            model.Add(sum(v.match_on_day[i, j, d] for (i, j) in top_matches) <= max_matches)

        elif ctype == "top_match_min":
            d = _day_index(constraint["day"])
            min_matches = constraint["min_matches"]
            top_matches = [(i, j) for (i, j) in ALL_MATCHES if i in TOP_TEAMS and j in TOP_TEAMS]
            model.Add(sum(v.match_on_day[i, j, d] for (i, j) in top_matches) >= min_matches)

        elif ctype == "home_count_range":
            t = _resolve_team(constraint["team"])
            min_home = constraint.get("min_home")
            max_home = constraint.get("max_home")
            if min_home is not None:
                model.Add(sum(v.home_on_day[t, d] for d in range(NUM_DAYS)) >= min_home)
            if max_home is not None:
                model.Add(sum(v.home_on_day[t, d] for d in range(NUM_DAYS)) <= max_home)

        else:
            raise ValueError(f"Type de contrainte personnalisé inconnu : {ctype}")


def add_all_constraints(model, v: TournamentVars, custom_constraints: list = None):
    """Ajoute toutes les contraintes et définit l'objectif (minimiser les breaks)."""
    add_structure(model, v)
    add_balance(model, v)
    add_stadiums(model, v)
    add_derbys(model, v)
    add_tv(model, v)
    add_fatigue(model, v)
    add_european(model, v)
    if custom_constraints:
        add_custom_constraints(model, v, custom_constraints)

    # Objectif: minimiser les breaks (2 dom ou 2 ext consécutifs)
    breaks = []
    for t in range(NUM_TEAMS):
        for d in range(NUM_DAYS - 1):
            bh = model.NewBoolVar(f"break_h_{t}_{d}")
            model.AddBoolAnd([v.home_on_day[t, d], v.home_on_day[t, d + 1]]).OnlyEnforceIf(bh)
            model.AddBoolOr([v.home_on_day[t, d].Not(), v.home_on_day[t, d + 1].Not()]).OnlyEnforceIf(bh.Not())
            breaks.append(bh)

            ba = model.NewBoolVar(f"break_a_{t}_{d}")
            model.AddBoolAnd([v.away_on_day[t, d], v.away_on_day[t, d + 1]]).OnlyEnforceIf(ba)
            model.AddBoolOr([v.away_on_day[t, d].Not(), v.away_on_day[t, d + 1].Not()]).OnlyEnforceIf(ba.Not())
            breaks.append(ba)

    model.Minimize(sum(breaks))
    return breaks
