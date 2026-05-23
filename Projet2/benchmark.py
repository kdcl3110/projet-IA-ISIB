"""
Benchmark : Minimax pur vs Alpha-Beta — comparaison nœuds / temps / profondeur
==============================================================================
Lance ce script depuis le dossier Projet2 :
    python benchmark.py

Produit un tableau prêt à coller dans le rapport (Figure 3).
"""

import math
import time

from abalone import config
from abalone.grid import AbaloneGrid
from abalone.ai import alphabeta_edu
from abalone.ai.alphabeta_edu import heuristique_edu

# ── Minimax pur (sans élagage) ────────────────────────────────────────────────

compteur_minimax = 0


def minimax_pur(plateau, profondeur, joueur_max):
    """Minimax sans aucun élagage — sert de référence pour mesurer le gain d'Alpha-Beta."""
    global compteur_minimax

    if plateau.query.check_win(joueur_max):
        return (math.inf if joueur_max else -math.inf), -1

    if profondeur == 0:
        return heuristique_edu(plateau, joueur_max), -1

    score = -math.inf if joueur_max else math.inf
    meilleur_coup = -1

    for successeur in plateau.moves(joueur_max):
        compteur_minimax += 1
        copie = plateau.deep_copy()
        copie.move(*successeur)
        score_fils, _ = minimax_pur(copie, profondeur - 1, not joueur_max)

        if joueur_max and score_fils > score:
            score = score_fils
            meilleur_coup = successeur
        elif not joueur_max and score_fils < score:
            score = score_fils
            meilleur_coup = successeur

    return score, meilleur_coup


# ── Benchmark ─────────────────────────────────────────────────────────────────

def run_benchmark(profondeurs=(1, 2, 3)):
    positions = config.initialize('standard')
    grid = AbaloneGrid(positions)
    joueur = config.BLACK   # Noir commence

    print()
    print("=" * 72)
    print("  BENCHMARK : Minimax pur vs Alpha-Beta")
    print("  Position : départ standard, joueur = Noir")
    print("=" * 72)
    print(f"  {'Prof.':>6}  {'Algo':<14}  {'Nœuds':>10}  {'Temps (ms)':>11}  {'Score':>8}")
    print("  " + "-" * 58)

    resultats = []

    for d in profondeurs:
        # ── Alpha-Beta ──
        alphabeta_edu.compteur_noeuds = 0
        t0 = time.perf_counter()
        score_ab, _ = alphabeta_edu.alphabeta_edu(
            grid, d, joueur, -math.inf, math.inf
        )
        t_ab = (time.perf_counter() - t0) * 1000
        n_ab = alphabeta_edu.compteur_noeuds

        # ── Minimax pur ──
        global compteur_minimax
        compteur_minimax = 0
        t0 = time.perf_counter()
        score_mm, _ = minimax_pur(grid, d, joueur)
        t_mm = (time.perf_counter() - t0) * 1000
        n_mm = compteur_minimax

        ratio_noeuds = n_mm / n_ab if n_ab > 0 else float('inf')
        ratio_temps  = t_mm / t_ab  if t_ab > 0 else float('inf')

        print(f"  {d:>6}  {'Alpha-Beta':<14}  {n_ab:>10,}  {t_ab:>10.1f}  {score_ab:>8}")
        print(f"  {d:>6}  {'Minimax pur':<14}  {n_mm:>10,}  {t_mm:>10.1f}  {score_mm:>8}")
        print(f"  {'':>6}  {'-> gain x':<14}  {ratio_noeuds:>10.1f}x  {ratio_temps:>9.1f}x")
        print("  " + "-" * 58)

        resultats.append({
            "profondeur": d,
            "ab_noeuds": n_ab, "ab_temps": t_ab, "ab_score": score_ab,
            "mm_noeuds": n_mm, "mm_temps": t_mm, "mm_score": score_mm,
            "ratio_noeuds": ratio_noeuds, "ratio_temps": ratio_temps,
        })

    print()
    print("  Note : les scores Alpha-Beta et Minimax pur doivent être identiques.")
    scores_ok = all(r["ab_score"] == r["mm_score"] for r in resultats)
    print(f"  Vérification scores : {'OK' if scores_ok else 'DIFFÉRENCE DÉTECTÉE !'}")
    print()

    return resultats


if __name__ == "__main__":
    # Profondeur 3 peut prendre quelques minutes avec Minimax pur.
    # Retirer 3 de la liste si trop long sur votre machine.
    run_benchmark(profondeurs=[1, 2, 3])
