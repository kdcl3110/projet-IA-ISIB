import json
from ortools.sat.python import cp_model
from config import TEAMS, TOP_TEAMS, DERBYS, SHARED_STADIUMS, NUM_DAYS, ALL_MATCHES
from model import TournamentVars

STATUS_NAMES = {
    cp_model.OPTIMAL:       "OPTIMAL",
    cp_model.FEASIBLE:      "FAISABLE (pas nécessairement optimal)",
    cp_model.INFEASIBLE:    "INFAISABLE",
    cp_model.MODEL_INVALID: "MODÈLE INVALIDE",
    cp_model.UNKNOWN:       "INCONNU (timeout?)",
}


def display_solution_count(status, solutions: list, limit: int, wall_time: float):
    """
    Shows how many optimal solutions were found and prints each calendar.
    If solution_count >= limit, the enumeration was capped — constraints may need tightening.
    """
    print(f"\n{'='*70}")
    print("ÉNUMÉRATION DES SOLUTIONS OPTIMALES")
    print(f"{'='*70}")
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE) or not solutions:
        print("  Aucune solution trouvée.")
        return

    n = len(solutions)
    capped = n >= limit
    breaks = solutions[0]["breaks"]

    if capped:
        print(f"  ≥ {n} solution(s) optimale(s) trouvée(s) — limite d'énumération atteinte.")
        print("  ⚠ Le problème n'est pas assez contraint (trop de solutions).")
    else:
        print(f"  {n} solution(s) optimale(s) — {breaks} break(s) chacune.")

    print(f"  Temps de résolution : {wall_time:.2f}s")

    for idx, sol in enumerate(solutions, 1):
        print(f"\n  {'─'*66}")
        print(f"  SOLUTION {idx}/{n}  ({sol['breaks']} breaks)")
        print(f"  {'─'*66}")
        _display_calendar_compact(sol["calendar"])


def _display_calendar_compact(calendar: dict):
    """Prints a compact one-line-per-day view of a calendar snapshot."""
    derby_set = {(min(a, b), max(a, b)) for (a, b) in DERBYS}
    for d in range(NUM_DAYS):
        matches_str = ",  ".join(
            f"{TEAMS[ht]['name']} vs {TEAMS[at]['name']}"
            + (" ⚡" if (min(ht, at), max(ht, at)) in derby_set else "")
            for (ht, at) in calendar[d]
        )
        print(f"    J{d + 1}: {matches_str}")


def display_results(solver, status, v: TournamentVars):
    print(f"\nStatut: {STATUS_NAMES.get(status, 'INCONNU')}")
    print(f"Temps de résolution: {solver.WallTime():.2f}s")

    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        print("\nAucune solution trouvée.")
        print(solver.ResponseStats())
        return

    print(f"Nombre de breaks: {int(solver.ObjectiveValue())}\n")
    calendar = _build_calendar(solver, v)
    _display_calendar(calendar)
    _display_stats(solver, v)
    _verify_constraints(solver, v)
    _export_json(solver, status, calendar, v)


# --- helpers privés ---

def _build_calendar(solver, v: TournamentVars) -> dict:
    calendar = {d: [] for d in range(NUM_DAYS)}
    for (i, j) in ALL_MATCHES:
        d = solver.Value(v.match_day[i, j])
        ht, at = (i, j) if solver.Value(v.home[i, j]) else (j, i)
        calendar[d].append((ht, at))
    return calendar


def _display_calendar(calendar: dict):
    derby_set = {(min(a, b), max(a, b)) for (a, b) in DERBYS}
    print("=" * 70)
    print("CALENDRIER DU TOURNOI")
    print("=" * 70)
    for d in range(NUM_DAYS):
        print(f"\n{'─' * 50}\n  JOURNÉE {d + 1}\n{'─' * 50}")
        for (ht, at) in calendar[d]:
            derby = " ⚡DERBY" if (min(ht, at), max(ht, at)) in derby_set else ""
            top   = " 📺TOP"  if ht in TOP_TEAMS and at in TOP_TEAMS        else ""
            print(f"  {TEAMS[ht]['name']:>22} (dom) vs {TEAMS[at]['name']:<22}{derby}{top}")


def _display_stats(solver, v: TournamentVars):
    print(f"\n{'=' * 70}\nSTATISTIQUES PAR ÉQUIPE\n{'=' * 70}")
    print(f"{'Équipe':<24} {'Dom':>4} {'Ext':>4} {'Breaks':>7}\n{'─' * 45}")
    for t in range(len(TEAMS)):
        n_home = sum(solver.Value(v.home_on_day[t, d]) for d in range(NUM_DAYS))
        n_breaks = sum(
            1 for d in range(NUM_DAYS - 1)
            if solver.Value(v.home_on_day[t, d]) == solver.Value(v.home_on_day[t, d + 1])
        )
        print(f"{TEAMS[t]['name']:<24} {n_home:>4} {NUM_DAYS - n_home:>4} {n_breaks:>7}")


def _verify_constraints(solver, v: TournamentVars):
    print(f"\n{'=' * 70}\nVÉRIFICATION DES CONTRAINTES\n{'=' * 70}")

    print("\nDerbys:")
    for (a, b) in DERBYS:
        k = (min(a, b), max(a, b))
        print(f"  {TEAMS[a]['name']} vs {TEAMS[b]['name']} → Journée {solver.Value(v.match_day[k]) + 1}")

    print("\nStades partagés:")
    for (t1, t2) in SHARED_STADIUMS:
        conflicts = sum(
            1 for d in range(NUM_DAYS)
            if solver.Value(v.home_on_day[t1, d]) == 1 and solver.Value(v.home_on_day[t2, d]) == 1
        )
        print(f"  {TEAMS[t1]['name']} & {TEAMS[t2]['name']}: {conflicts} conflit(s)")

    top_matches = [(i, j) for (i, j) in ALL_MATCHES if i in TOP_TEAMS and j in TOP_TEAMS]
    print("\nMatchs Top4 vs Top4 par journée:")
    for d in range(NUM_DAYS):
        n = sum(solver.Value(v.match_on_day[i, j, d]) for (i, j) in top_matches)
        print(f"  Journée {d + 1}: {n} match(s)")

    print("\nSéquences domicile(D)/extérieur(E):")
    for t in range(len(TEAMS)):
        seq = " ".join("D" if solver.Value(v.home_on_day[t, d]) else "E" for d in range(NUM_DAYS))
        print(f"  {TEAMS[t]['name']:<24} {seq}")


def _export_json(solver, status, calendar: dict, v: TournamentVars):
    data = {
        "status":       STATUS_NAMES.get(status),
        "solve_time":   round(solver.WallTime(), 2),
        "total_breaks": int(solver.ObjectiveValue()),
        "calendar": {
            f"Journée {d + 1}": [{"home": TEAMS[ht]["name"], "away": TEAMS[at]["name"]} for (ht, at) in calendar[d]]
            for d in range(NUM_DAYS)
        },
        "stats": {
            TEAMS[t]["name"]: {
                "home": sum(solver.Value(v.home_on_day[t, d]) for d in range(NUM_DAYS)),
                "away": sum(1 - solver.Value(v.home_on_day[t, d]) for d in range(NUM_DAYS)),
            }
            for t in range(len(TEAMS))
        },
    }
    with open("tournament_result.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("\nRésultats exportés dans tournament_result.json")
