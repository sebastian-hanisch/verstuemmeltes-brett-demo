"""Orakel für den kopierten CDCL-Kern, unabhängig von seinem Code:

1. Antwort gegen Wahrheitstafel (kleine Zufalls-3-SAT-Formeln) bzw. gegen die Aufzählung aller Teilmengen (kleine
   Bretter); jedes Modell wird gegen die Klauseln bzw. als exakte Überdeckung geprüft.
2. Bei „unerfüllbar“ wird das Beweisprotokoll Zeile für Zeile mit einem eigenen, einfachen RUP-Prüfer nachgerechnet: jede
   gelernte Klausel folgt durch Einheitspropagation aus den Klauseln davor, am Ende die leere Klausel."""

from itertools import product

import vsb_cdcl
from conftest import tilings_by_enumeration
from vsb_board import corridor_boards, mixed_corners, mutilated
from vsb_core import is_exact_cover
from vsb_rng import SplitMix64
from vsb_sat import cnf
from test_oracle_verstuemmeltes_brett import small_boards


def _satisfies(clauses, assignment):
    return all(any(assignment[abs(l)] == (l > 0) for l in c) for c in clauses)


def _truth_table(n, clauses):
    return any(_satisfies(clauses, dict(zip(range(1, n + 1), values))) for values in product((False, True), repeat=n))


def _unit_propagate(clauses, assumed):
    """Einheitspropagation ohne Datenstruktur: True, wenn sie auf eine leere Klausel läuft (Konflikt)."""
    value = {}
    for lit in assumed:
        if value.get(abs(lit), lit > 0) != (lit > 0):
            return True
        value[abs(lit)] = lit > 0
    changed = True
    while changed:
        changed = False
        for clause in clauses:
            open_lits = []
            for lit in clause:
                if abs(lit) not in value:
                    open_lits.append(lit)
                elif value[abs(lit)] == (lit > 0):
                    break
            else:
                if not open_lits:
                    return True
                if len(set(open_lits)) == 1:
                    value[abs(open_lits[0])] = open_lits[0] > 0
                    changed = True
    return False


def check_rup_proof(clauses, proof):
    """Jede Zeile („a“, Klausel) ist RUP bezüglich der Klauseln davor; „d“ streicht; am Ende steht die leere Klausel."""
    database = [list(c) for c in clauses]
    for kind, clause in proof:
        if kind == "d":
            database.remove(next(c for c in database if sorted(c) == sorted(clause)))
            continue
        assert _unit_propagate(database, [-lit for lit in clause]), f"Zeile folgt nicht: {clause}"
        database.append(list(clause))
    assert proof and proof[-1] == ("a", []), "das Protokoll endet nicht mit der leeren Klausel"
    return len(proof)


def test_der_pruefer_lehnt_eine_falsche_zeile_ab():
    clauses = [[1, 2], [-1, 2]]
    assert check_rup_proof(clauses + [[-2]], [("a", [])])
    try:
        check_rup_proof(clauses, [("a", [1]), ("a", [])])
    except AssertionError:
        return
    raise AssertionError("falsche Zeile angenommen")


def test_cdcl_gegen_wahrheitstafel_auf_zufallsformeln():
    rng = SplitMix64(4711)
    answers = set()
    for case in range(120):
        n = 4 + rng.below(7)
        clauses = []
        for _ in range(int(4.3 * n)):
            variables = []
            while len(variables) < 3:
                v = 1 + rng.below(n)
                if v not in variables:
                    variables.append(v)
            clauses.append([v if rng.below(2) else -v for v in variables])
        result = vsb_cdcl.solve(n, [list(c) for c in clauses], seed=case % 5, noise=True, proof=True)
        expected = _truth_table(n, clauses)
        assert result.antwort is expected
        if expected:
            assert _satisfies(clauses, result.modell)
        else:
            check_rup_proof(clauses, result.beweis)
        answers.add(expected)
    assert answers == {True, False}


def test_cdcl_auf_kleinen_brettern_gegen_alle_teilmengen():
    answers = set()
    for k, puzzle in enumerate(small_boards(100, seed=99)):
        n, clauses = cnf(puzzle.problem)
        if n == 0:
            continue
        result = vsb_cdcl.solve(n, [list(c) for c in clauses], seed=k % 5, noise=True, proof=True)
        expected = bool(tilings_by_enumeration(puzzle.problem))
        assert result.antwort is expected
        if expected:
            assert is_exact_cover(puzzle.problem, [o for o in range(n) if result.modell[o + 1]])
        else:
            check_rup_proof(clauses, result.beweis)
        answers.add(expected)
    assert answers == {True, False}


def test_beweise_der_unloesbaren_bretter_der_app_sind_gueltig():
    for puzzle in (mutilated(4), mutilated(6), corridor_boards(4), corridor_boards(6)):
        n, clauses = cnf(puzzle.problem)
        for seed in range(5):
            result = vsb_cdcl.solve(n, [list(c) for c in clauses], seed=seed, noise=True, proof=True)
            assert result.antwort is False
            assert check_rup_proof(clauses, result.beweis) >= result.stat["konflikte"] - 1


def test_loesbares_brett_der_kontrolle_hat_ein_modell():
    puzzle = mixed_corners(6)
    n, clauses = cnf(puzzle.problem)
    result = vsb_cdcl.solve(n, clauses, seed=2, noise=True)
    assert result.antwort is True
    assert is_exact_cover(puzzle.problem, [o for o in range(n) if result.modell[o + 1]])
