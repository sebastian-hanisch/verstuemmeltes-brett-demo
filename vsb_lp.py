"""LP-Relaxation der exakten Überdeckung: x >= 0 mit A x = 1 (HiGHS, duales Simplex). Gemeldet werden nur der Status
(zulässig oder nicht) und eine Ecklösung; welche Ecke HiGHS liefert, kann von der Version abhängen."""

from __future__ import annotations

from typing import NamedTuple

from vsb_core import Problem

TOLERANCE = 1e-7


class LpResult(NamedTuple):
    feasible: bool
    x: tuple | None      # eine Ecklösung, falls zulässig


def incidence(problem: Problem):
    """Die 0/1-Matrix A (Zeilen = Items, Spalten = Optionen)."""
    import numpy as np

    matrix = np.zeros((problem.n_items, problem.n_options))
    for o, option in enumerate(problem.options):
        for i in option:
            matrix[i, o] = 1.0
    return matrix


def lp_status(problem: Problem) -> LpResult:
    """Löst das reine Zulässigkeitsproblem. Sekundäre Items sind nicht vorgesehen (`ValueError`)."""
    if problem.n_primary != problem.n_items:
        raise ValueError("die LP ist nur für primäre Items geschrieben")
    if problem.n_items == 0:
        return LpResult(True, (0.0,) * problem.n_options)
    if problem.n_options == 0:
        return LpResult(False, None)
    from scipy.optimize import linprog

    result = linprog([0.0] * problem.n_options, A_eq=incidence(problem), b_eq=[1.0] * problem.n_items,
                     bounds=(0, None), method="highs-ds")
    if result.status == 0:
        return LpResult(True, tuple(float(v) for v in result.x))
    if result.status == 2:
        return LpResult(False, None)
    raise RuntimeError(f"HiGHS meldet Status {result.status}: {result.message}")


def classify_vertex(x, tolerance: float = TOLERANCE) -> str:
    """„ganzzahlig“ (nur 0 und 1), „halbzahlig“ (0, 1/2, 1, mindestens einmal 1/2) oder „gebrochen“."""
    halves = False
    for value in x:
        if min(abs(value), abs(value - 1.0)) <= tolerance:
            continue
        if abs(value - 0.5) <= tolerance:
            halves = True
        else:
            return "gebrochen"
    return "halbzahlig" if halves else "ganzzahlig"
