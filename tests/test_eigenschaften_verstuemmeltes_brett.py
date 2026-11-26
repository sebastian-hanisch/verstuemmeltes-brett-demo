"""Eigenschaften, die unabhängig vom richtigen Ergebnis gelten müssen, und Referenzwerte aus Quellen.

Referenzwerte: Dominopflasterungen 2×2, 4×4, 6×6, 8×8 (OEIS A004003); ohne zwei Ecken derselben Seite 2 436 304 (auch in
der kasteleyn-demo, dort mit einer Determinante gerechnet); Knuth, „Dancing Links“ (2000), verstümmeltes 8×8-Brett:
13 922 Wege, auf denen seine Suche (DLX) 30 der 31 Steine legt."""

from vsb_board import mixed_corners, mutilated, random_holes, renumbered
from vsb_core import solve
from vsb_graph import check_certificate, color_weights, hall_weights, hall_witness, has_perfect_matching, max_matching
from vsb_instanzen import Puzzle, domino
from vsb_lp import lp_status
from vsb_region import MODES, search_with_check
from vsb_rng import SplitMix64
from vsb_search import deepest_partial, memo_count


def _mirror_removed(rows, cols, removed, how):
    if how == "spiegeln":
        return tuple((r, cols - 1 - c) for r, c in removed), rows, cols
    return tuple((c, r) for r, c in removed), cols, rows      # transponieren


def _random_removed(rng, rows, cols, share=25):
    return tuple((r, c) for c in range(cols) for r in range(rows) if rng.below(100) < share)


def test_spiegeln_und_drehen_aendert_weder_matching_noch_loesungszahl():
    rng = SplitMix64(5)
    for _ in range(40):
        rows, cols = 4, 5
        removed = _random_removed(rng, rows, cols)
        original = domino(rows, cols, removed)
        for how in ("spiegeln", "transponieren"):
            other_removed, r2, c2 = _mirror_removed(rows, cols, removed, how)
            other = domino(r2, c2, other_removed)
            assert len(max_matching(original.cells)) in (len(max_matching(other.cells)), len(max_matching(other.cells, 1)))
            assert memo_count(original.problem).solutions == memo_count(other.problem).solutions


def test_umnummerieren_aendert_nie_die_loesungszahl_und_nie_den_status_der_lp():
    rng = SplitMix64(8)
    for case in range(30):
        puzzle = domino(4, 4, _random_removed(rng, 4, 4, 15))
        again = renumbered(puzzle, case)
        assert solve(again.problem).solutions == solve(puzzle.problem).solutions
        if puzzle.problem.n_items:
            assert lp_status(again.problem).feasible == lp_status(puzzle.problem).feasible


def test_pruefungen_aendern_nie_die_loesungszahl_auf_zufallsbrettern():
    rng = SplitMix64(21)
    for _ in range(30):
        puzzle = random_holes(6, 1 + rng.below(4), rng)
        counts = {search_with_check(puzzle, mode, node_budget=200_000).solutions for mode in MODES}
        assert len(counts) == 1


def test_pruefungen_sparen_nie_knoten_zu_wenig():
    rng = SplitMix64(22)
    for _ in range(30):
        puzzle = random_holes(6, 2, rng)
        base = search_with_check(puzzle, "keine", node_budget=200_000)
        for mode in ("paritaet", "farbe"):
            assert search_with_check(puzzle, mode, node_budget=200_000).nodes <= base.nodes


def test_jedes_zertifikat_ist_gueltig_und_bipartit_ist_lp_gleich_matching():
    rng = SplitMix64(33)
    dead = 0
    for case in range(60):
        puzzle = random_holes(6, 2 + case % 5, rng)
        solvable = has_perfect_matching(puzzle.cells)
        assert lp_status(puzzle.problem).feasible == solvable
        witness = hall_witness(puzzle.cells)
        assert (witness is None) == solvable
        if not solvable:
            dead += 1
            check = check_certificate(puzzle.problem, hall_weights(puzzle.cells, witness))
            assert check.worst <= 0 and check.total > 0
        assert check_certificate(puzzle.problem, color_weights(puzzle.cells)).worst == 0
    assert dead > 5


def test_merken_nie_mehr_knoten_als_die_suche_ohne_gedaechtnis():
    for puzzle in (mutilated(4), mutilated(6), mixed_corners(4), mixed_corners(6)):
        for rule in ("smallest", "first"):
            assert memo_count(puzzle.problem, rule).nodes <= solve(puzzle.problem, rule=rule).nodes


def test_dominozahlen_wie_in_der_literatur():
    for n, count in ((2, 2), (4, 36), (6, 6728), (8, 12_988_816)):
        assert memo_count(domino(n, n).problem).solutions == count
    assert memo_count(mixed_corners(8).problem).solutions == 2_436_304
    assert isinstance(mixed_corners(4), Puzzle)


def test_knuths_13922_zustaende_mit_30_steinen(tables):
    assert tables["suche"]["8"]["states_at_depth"] == 13_922 and tables["suche"]["8"]["depth"] == 30


def test_tiefste_teilpflasterung_deckt_nie_dasselbe_feld_zweimal():
    for puzzle in (mutilated(4), mutilated(6), renumbered(mutilated(6), 9)):
        deep = deepest_partial(puzzle.problem)
        used = [i for o in deep.chosen for i in puzzle.problem.options[o]]
        assert len(used) == len(set(used)) == 2 * deep.depth
        assert deep.depth == len(puzzle.cells) // 2 - 1     # am verstümmelten Brett fehlt immer genau ein Stein
