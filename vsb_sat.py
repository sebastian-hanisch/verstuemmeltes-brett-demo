"""Das Brett als Erfüllbarkeitsaufgabe (direkte Kodierung) und die Läufe mit dem kleinen CDCL-Löser `vsb_cdcl`.

Variable o + 1 heißt „Option o liegt“. Je Item: eine Klausel „mindestens eine seiner Optionen“ und für jedes Paar seiner
Optionen „nicht beide“. Eingestellt ist: Lernen, VSIDS, Phasenspeicher, Neustarts nach der Luby-Folge (Einheit 32),
zwei beobachtete Literale, kein Löschen, keine Vorverarbeitung, Rauschen in den Anfangsaktivitäten (SplitMix64).
Zähleinheit **Konflikte**; sie wird nie mit Suchknoten verrechnet."""

from __future__ import annotations

from itertools import combinations
from typing import NamedTuple, Sequence

import vsb_cdcl
from vsb_core import Problem


def cnf(problem: Problem) -> tuple[int, list[list[int]]]:
    """(Zahl der Variablen, Klauseln) der direkten Kodierung; nur für Aufgaben ohne sekundäre Items."""
    if problem.n_primary != problem.n_items:
        raise ValueError("kodiert werden nur primäre Items")
    per_item: list[list[int]] = [[] for _ in range(problem.n_items)]
    for o, option in enumerate(problem.options):
        for i in option:
            per_item[i].append(o + 1)
    clauses: list[list[int]] = []
    for variables in per_item:
        clauses.append(list(variables))
        for a, b in combinations(variables, 2):
            clauses.append([-a, -b])
    return problem.n_options, clauses


class Run(NamedTuple):
    seed: int
    answer: bool | None      # True erfüllbar, False unerfüllbar, None Budget erreicht
    conflicts: int


def run_cdcl(problem: Problem, seed: int, conflict_budget: int | None = None) -> Run:
    """Ein Lauf mit Löser-Seed `seed`."""
    n, clauses = cnf(problem)
    result = vsb_cdcl.solve(n, clauses, seed=seed, noise=True, conflict_budget=conflict_budget)
    return Run(seed, result.antwort, result.stat["konflikte"])


class Summary(NamedTuple):
    runs: tuple
    median: int | None       # Median der Konflikte; None, wenn ein Lauf am Budget hing
    low: int
    high: int
    open_runs: int           # Läufe ohne Antwort


def summarize(runs: Sequence[Run]) -> Summary:
    """Median (bei ungerader Zahl der mittlere Wert), kleinster und größter Wert über die Löser-Seeds."""
    values = sorted(run.conflicts for run in runs)
    open_runs = sum(run.answer is None for run in runs)
    if not values:
        raise ValueError("keine Läufe")
    middle = len(values) // 2
    median = values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) // 2
    return Summary(tuple(runs), None if open_runs else median, values[0], values[-1], open_runs)


def cdcl_series(problem: Problem, seeds: Sequence[int], conflict_budget: int | None = None) -> Summary:
    return summarize([run_cdcl(problem, seed, conflict_budget) for seed in seeds])
