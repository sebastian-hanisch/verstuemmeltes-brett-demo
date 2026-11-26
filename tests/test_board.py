"""Bretter: jede Regel an Handwerten."""

import pytest

import vsb_board as B
from vsb_core import solve
from vsb_rng import SplitMix64


def test_farben_und_nachbarn_von_hand():
    assert [B.color(x) for x in ((0, 0), (0, 1), (1, 0), (1, 1))] == [0, 1, 1, 0]
    assert B.color_counts([(0, 0), (0, 1), (1, 1)]) == (2, 1)
    present = {(0, 0), (0, 1), (1, 1), (2, 2)}
    assert sorted(B.neighbors((0, 1), present)) == [(0, 0), (1, 1)]
    assert B.isolated_cells([(0, 0), (0, 1), (1, 1), (2, 2)]) == [(2, 2)]


def test_verstuemmeltes_4x4_von_hand(hand):
    assert len(hand.cells) == 14 and hand.problem.n_options == 20
    assert (0, 0) not in hand.cells and (3, 3) not in hand.cells
    assert B.color_counts(hand.cells) == (6, 8)
    # spaltenweise: die ersten drei Items sind die Felder (1,0), (2,0), (3,0)
    assert hand.cells[:4] == ((1, 0), (2, 0), (3, 0), (0, 1))
    # je Feld erst die Lage nach unten, dann die nach rechts
    assert [hand.option_cells(o) for o in range(2)] == [((1, 0), (2, 0)), ((1, 0), (1, 1))]
    # jeder Stein deckt eines von jeder Farbe
    assert all(sorted(B.color(x) for x in hand.option_cells(o)) == [0, 1] for o in range(hand.problem.n_options))


def test_die_beiden_ecken_haben_dieselbe_farbe():
    for n in range(2, 12):
        assert B.color((0, 0)) == B.color((n - 1, n - 1))


def test_verschiedenfarbige_ecken():
    puzzle = B.mixed_corners(6)
    assert len(puzzle.cells) == 34 and B.color_counts(puzzle.cells) == (17, 17)
    assert B.color((0, 0)) != B.color((0, 5))
    with pytest.raises(ValueError):
        B.mixed_corners(5)


def test_zugeschnittene_rechtecke_nehmen_zwei_felder_derselben_farbe():
    for rows, cols in ((4, 4), (4, 6), (5, 6), (4, 8), (4, 12), (5, 4)):
        puzzle = B.cut_rectangle(rows, cols)
        zeros, ones = B.color_counts(puzzle.cells)
        assert abs(zeros - ones) == 2 and len(puzzle.cells) == rows * cols - 2
    assert (4, 4) not in B.cut_rectangle(5, 6).cells and (4, 4) in {(4, 4)}
    with pytest.raises(ValueError):
        B.cut_rectangle(3, 3)


def test_zwei_bretter_mit_flur_von_hand(corridor4):
    cells = corridor4.cells
    assert len(cells) == 30 and corridor4.problem.n_options == 43
    assert B.color_counts(cells) == (15, 15)
    assert sorted(c for c in cells if c[1] in (4, 5)) == [(2, 4), (2, 5)]
    left = [c for c in cells if c[1] < 4]
    right = [c for c in cells if c[1] > 5]
    assert B.color_counts(left) == (6, 8) and B.color_counts(right) == (8, 6)
    control = B.corridor_boards(4, balanced_each=True)
    assert B.color_counts([c for c in control.cells if c[1] < 4]) == (7, 7)
    without = B.corridor_boards(4, corridor=False)
    assert len(without.cells) == 28 and not any(c[1] in (4, 5) for c in without.cells)
    for bad in (2, 5):
        with pytest.raises(ValueError):
            B.corridor_boards(bad)


def test_zufallsloecher_je_farbe_und_gleicher_seed():
    a = B.random_holes(8, 4, SplitMix64(5))
    b = B.random_holes(8, 4, SplitMix64(5))
    assert a == b and len(a.cells) == 56 and B.color_counts(a.cells) == (28, 28)
    assert B.random_holes(8, 4, SplitMix64(6)) != a
    assert len(B.random_holes(4, 0, SplitMix64(1)).cells) == 16
    with pytest.raises(ValueError):
        B.random_holes(4, 9, SplitMix64(1))


def test_umnummerieren_behaelt_das_brett_und_die_loesungen():
    puzzle = B.mixed_corners(4)
    again = B.renumbered(puzzle, 3)
    assert sorted(again.cells) == sorted(puzzle.cells) and again.cells != puzzle.cells
    for o in range(puzzle.problem.n_options):
        assert sorted(again.option_cells(o)) == sorted(puzzle.option_cells(o))
    assert solve(again.problem).solutions == solve(puzzle.problem).solutions == 12


def test_graph_als_ueberdeckung():
    problem = B.graph_problem(3, ((0, 1), (1, 2), (2, 0)))
    assert problem.n_items == 3 and problem.options == ((0, 1), (1, 2), (0, 2))
    assert solve(problem).solutions == 0
