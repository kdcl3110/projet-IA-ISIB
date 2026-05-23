from dataclasses import dataclass, field
from config import NUM_TEAMS, NUM_DAYS, ALL_MATCHES


@dataclass
class TournamentVars:
    match_day:   dict = field(default_factory=dict)  # {(i,j)   -> IntVar}
    home:        dict = field(default_factory=dict)  # {(i,j)   -> BoolVar}  1 = i plays home
    match_on_day:dict = field(default_factory=dict)  # {(i,j,d) -> BoolVar}
    home_on_day: dict = field(default_factory=dict)  # {(t,d)   -> BoolVar}
    away_on_day: dict = field(default_factory=dict)  # {(t,d)   -> BoolVar}


def create_variables(model) -> TournamentVars:
    v = TournamentVars()
    for (i, j) in ALL_MATCHES:
        v.match_day[i, j] = model.NewIntVar(0, NUM_DAYS - 1, f"match_day_{i}_{j}")
        v.home[i, j]      = model.NewBoolVar(f"home_{i}_{j}")
        for d in range(NUM_DAYS):
            v.match_on_day[i, j, d] = model.NewBoolVar(f"mod_{i}_{j}_{d}")
    for t in range(NUM_TEAMS):
        for d in range(NUM_DAYS):
            v.home_on_day[t, d] = model.NewBoolVar(f"hod_{t}_{d}")
            v.away_on_day[t, d] = model.NewBoolVar(f"aod_{t}_{d}")
    return v


def link_variables(model, v: TournamentVars):
    """Coherence: match_day <-> match_on_day, and home/away_on_day <-> home + match_on_day."""
    # match_day <-> match_on_day
    for (i, j) in ALL_MATCHES:
        model.AddExactlyOne(v.match_on_day[i, j, d] for d in range(NUM_DAYS))
        for d in range(NUM_DAYS):
            model.Add(v.match_day[i, j] == d).OnlyEnforceIf(v.match_on_day[i, j, d])
            model.Add(v.match_day[i, j] != d).OnlyEnforceIf(v.match_on_day[i, j, d].Not())

    # home/away_on_day <-> home + match_on_day
    for t in range(NUM_TEAMS):
        for d in range(NUM_DAYS):
            home_ind, away_ind = [], []
            for (i, j) in ALL_MATCHES:
                if i == t:
                    bh = model.NewBoolVar(f"hi_{i}_{j}_{d}")
                    model.AddBoolAnd([v.match_on_day[i, j, d], v.home[i, j]]).OnlyEnforceIf(bh)
                    model.AddBoolOr([v.match_on_day[i, j, d].Not(), v.home[i, j].Not()]).OnlyEnforceIf(bh.Not())
                    home_ind.append(bh)

                    ba = model.NewBoolVar(f"ai_{i}_{j}_{d}")
                    model.AddBoolAnd([v.match_on_day[i, j, d], v.home[i, j].Not()]).OnlyEnforceIf(ba)
                    model.AddBoolOr([v.match_on_day[i, j, d].Not(), v.home[i, j]]).OnlyEnforceIf(ba.Not())
                    away_ind.append(ba)

                elif j == t:
                    bh = model.NewBoolVar(f"hj_{i}_{j}_{d}")
                    model.AddBoolAnd([v.match_on_day[i, j, d], v.home[i, j].Not()]).OnlyEnforceIf(bh)
                    model.AddBoolOr([v.match_on_day[i, j, d].Not(), v.home[i, j]]).OnlyEnforceIf(bh.Not())
                    home_ind.append(bh)

                    ba = model.NewBoolVar(f"aj_{i}_{j}_{d}")
                    model.AddBoolAnd([v.match_on_day[i, j, d], v.home[i, j]]).OnlyEnforceIf(ba)
                    model.AddBoolOr([v.match_on_day[i, j, d].Not(), v.home[i, j].Not()]).OnlyEnforceIf(ba.Not())
                    away_ind.append(ba)

            if home_ind:
                model.Add(sum(home_ind) == 1).OnlyEnforceIf(v.home_on_day[t, d])
                model.Add(sum(home_ind) == 0).OnlyEnforceIf(v.home_on_day[t, d].Not())
            if away_ind:
                model.Add(sum(away_ind) == 1).OnlyEnforceIf(v.away_on_day[t, d])
                model.Add(sum(away_ind) == 0).OnlyEnforceIf(v.away_on_day[t, d].Not())
