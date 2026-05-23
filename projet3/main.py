"""
PLANIFICATEUR DE TOURNOI DE FOOTBALL - ROUND ROBIN
Programmation par Contraintes - Google OR-Tools CP-SAT
"""
import sys
import json
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from ortools.sat.python import cp_model

from config import NUM_TEAMS, NUM_DAYS, ALL_MATCHES, CUSTOM_CONSTRAINTS_FILE, CONSTRAINT_PARAMS
from model import create_variables, link_variables, TournamentVars
from constraints import add_all_constraints
from display import display_results, display_solution_count

SOLUTION_LIMIT = 10  # cap on enumerated optimal solutions

print("=" * 70)
print("PLANIFICATEUR DE TOURNOI DE FOOTBALL - ROUND ROBIN")
print(f"{NUM_TEAMS} équipes | {NUM_DAYS} journées | {len(ALL_MATCHES)} matchs")
print("=" * 70)


def load_custom_constraints():
    path = Path(__file__).parent / CUSTOM_CONSTRAINTS_FILE
    if not path.exists():
        print(f"Aucune contrainte personnalisée chargée ({CUSTOM_CONSTRAINTS_FILE} absent).")
        return []
    with path.open(encoding="utf-8") as f:
        constraints = json.load(f)
    print(f"Chargement de {len(constraints)} contrainte(s) personnalisée(s) depuis {CUSTOM_CONSTRAINTS_FILE}.")
    return constraints


def apply_param_overrides(custom_constraints):
    """
    Extracts set_param entries, applies them to CONSTRAINT_PARAMS (shared dict),
    and returns the remaining constraints for normal constraint building.

    Example JSON entry:
        {"type": "set_param", "param": "MAX_CONSEC_SAME_SIDE", "value": 1}
    Available params: MAX_CONSEC_SAME_SIDE, MIN_HOME_TOTAL, MAX_HOME_TOTAL, MAX_AWAY_IN_4_DAYS
    """
    overrides = [c for c in custom_constraints if c.get("type") == "set_param"]
    if overrides:
        print("\nModifications de paramètres :")
    for c in overrides:
        param, value = c["param"], c["value"]
        if param not in CONSTRAINT_PARAMS:
            raise ValueError(
                f"Paramètre inconnu : '{param}'. "
                f"Disponibles : {list(CONSTRAINT_PARAMS)}"
            )
        print(f"  {param} : {CONSTRAINT_PARAMS[param]} → {value}")
        CONSTRAINT_PARAMS[param] = value
    return [c for c in custom_constraints if c.get("type") != "set_param"]


class TournamentSolutionCallback(cp_model.CpSolverSolutionCallback):
    """
    Accumulates all optimal solutions (up to `limit`) during enumeration.
    Each solution is stored as a calendar snapshot {day: [(home_team, away_team)]}.
    """

    def __init__(self, v: TournamentVars, limit: int):
        super().__init__()
        self._v = v
        self._limit = limit
        self._solutions = []

    def on_solution_callback(self):
        calendar = {d: [] for d in range(NUM_DAYS)}
        for (i, j) in ALL_MATCHES:
            d = self.Value(self._v.match_day[i, j])
            ht, at = (i, j) if self.Value(self._v.home[i, j]) else (j, i)
            calendar[d].append((ht, at))
        self._solutions.append({
            "breaks": int(self.ObjectiveValue()),
            "calendar": calendar,
        })
        if len(self._solutions) >= self._limit:
            self.StopSearch()

    @property
    def solution_count(self):
        return len(self._solutions)

    @property
    def solutions(self):
        return self._solutions


# ── Build model ───────────────────────────────────────────────────────────────
custom_constraints = load_custom_constraints()
remaining = apply_param_overrides(custom_constraints)

model = cp_model.CpModel()
v = create_variables(model)
link_variables(model, v)
breaks = add_all_constraints(model, v, remaining)

# ── Phase 1 : find the optimal objective value ────────────────────────────────
solver = cp_model.CpSolver()
solver.parameters.max_time_in_seconds = 300
solver.parameters.num_workers = 4
status = solver.Solve(model)

if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    display_solution_count(status, [], SOLUTION_LIMIT, solver.WallTime())
else:
    optimal_breaks = int(solver.ObjectiveValue())
    print(f"\nOptimal trouvé : {optimal_breaks} break(s). Énumération de toutes les solutions optimales...")

    # ── Phase 2 : enumerate all solutions achieving the optimal value ─────────
    model.Add(sum(breaks) <= optimal_breaks)  # fix ceiling to prune suboptimal paths
    solver2 = cp_model.CpSolver()
    solver2.parameters.max_time_in_seconds = 300
    solver2.parameters.num_workers = 1        # required for enumerate_all_solutions
    solver2.parameters.enumerate_all_solutions = True

    callback = TournamentSolutionCallback(v, limit=SOLUTION_LIMIT)
    status2 = solver2.Solve(model, callback)

    # ── Display ───────────────────────────────────────────────────────────────
    display_solution_count(status2, callback.solutions, SOLUTION_LIMIT, solver2.WallTime())
    if callback.solutions:
        display_results(solver2, status2, v)
