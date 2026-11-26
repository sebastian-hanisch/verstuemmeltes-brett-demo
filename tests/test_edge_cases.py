"""Randfälle: leeres Brett, ungerade Feldzahl, einzeln stehendes Feld, Knotenbudget, kleinste Größen, Grenzen der Regler."""

import pytest

import vsb_runs as R
from vsb_board import corridor_boards, cut_rectangle, mutilated, random_holes
from vsb_core import solve
from vsb_evaluation import saving_percent, verdict_core, verdict_search
from vsb_graph import hall_witness, has_perfect_matching
from vsb_holes import examine
from vsb_instanzen import domino
from vsb_lp import lp_status
from vsb_region import MODES, search_with_check
from vsb_rng import SplitMix64
from vsb_search import deepest_partial, memo_count


def test_brett_ohne_felder_hat_genau_eine_pflasterung():
    empty = domino(2, 2, ((0, 0), (0, 1), (1, 0), (1, 1)))
    assert empty.problem.n_items == 0
    result = solve(empty.problem)
    assert (result.solutions, result.nodes) == (1, 0)
    assert memo_count(empty.problem).solutions == 1
    assert has_perfect_matching(empty.cells) and hall_witness(empty.cells) is None
    assert lp_status(empty.problem).feasible
    assert search_with_check(empty, "farbe").solutions == 1


def test_ungerade_feldzahl_hat_keine_pflasterung():
    puzzle = domino(3, 3)
    assert solve(puzzle.problem).solutions == 0 and not lp_status(puzzle.problem).feasible
    assert hall_witness(puzzle.cells) is not None


def test_einzeln_stehendes_feld_braucht_null_knoten():
    puzzle = domino(3, 3, ((0, 1), (1, 0), (2, 2)))
    assert examine(puzzle, 100).nodes == 0 and examine(puzzle, 100).isolated
    assert search_with_check(puzzle, "farbe").nodes == 0


def test_verstuemmeltes_2x2_und_3x3():
    two = mutilated(2)                       # zwei Felder derselben Farbe, kein Stein möglich
    assert two.problem.n_options == 0 and solve(two.problem).solutions == 0
    assert not lp_status(two.problem).feasible
    with pytest.raises(ValueError):
        mutilated(1)


def test_budget_wird_nie_als_unloesbar_gemeldet():
    deep = deepest_partial(mutilated(6).problem, node_budget=50)
    assert deep.aborted
    kind, text = verdict_search(6, "spalten", 0, deep.nodes, deep.solutions, True, 944, [944])
    assert kind == "warning" and "nicht entschieden" in text and "keine Pflasterung" not in text
    kind, text = verdict_core(10, 20_000_000, True, (48, 50), False)
    assert kind == "warning" and "nichts entschieden" in text.replace("**", "")


def test_regler_grenzen_der_bretter():
    with pytest.raises(ValueError):
        corridor_boards(3)
    with pytest.raises(ValueError):
        cut_rectangle(1, 4)
    with pytest.raises(ValueError):
        random_holes(8, 40, SplitMix64(0))
    with pytest.raises(KeyError):
        R.board_for("x4")


def test_jede_fassung_der_pruefung_am_minimum():
    for mode in MODES:
        assert search_with_check(mutilated(2), mode).solutions == 0


def test_ersparnis_ohne_ausgangswert_ist_null():
    assert saving_percent(0, 0) == 0.0 and saving_percent(10, 10) == 0.0 and saving_percent(10, 5) == 50.0


def test_kein_passendes_loecherbrett_wird_gemeldet():
    # bei k = 1 ist in dieser Folge jedes Brett lösbar
    assert R.first_hole_board(6, 1, 1, True, count=20) is None
