"""Gebietsprüfung, LP, Kodierung/CDCL-Zusammenfassung, Zufallslöcher und kleinster Baum, je an Handwerten."""

import pytest

import vsb_region as G
from conftest import tilings_by_enumeration
from vsb_board import cut_rectangle, graph_problem, mixed_corners, mutilated, random_holes
from vsb_core import is_exact_cover, solve
from vsb_holes import Board, board_number, examine, hole_series, median_upper, split
from vsb_instanzen import domino
from vsb_lp import classify_vertex, incidence, lp_status
from vsb_mintree import min_tree, option_lists
from vsb_rng import SplitMix64
from vsb_sat import Run, cdcl_series, cnf, run_cdcl, summarize
from vsb_core import build_masks, root_state
import vsb_cdcl


# ------------------------------------------------------------------------------------------------------- Gebietsprüfung

def test_fluten_und_gebiete_von_hand():
    # Reihe 1×4: Feld 0-1-2-3; Feld 1 belegt trennt in {0} und {2, 3}
    near = G.neighbor_masks(((0, 0), (0, 1), (0, 2), (0, 3)))
    assert near == (0b0010, 0b0101, 0b1010, 0b0100)
    assert G.flood(0b0001, 0b1101, near) == (0b0001, 1)
    assert G.flood(0b0100, 0b1101, near) == (0b1100, 2)
    assert G.components(0b1101, near) == [0b0001, 0b1100]
    zeros = G.color_mask(((0, 0), (0, 1), (0, 2), (0, 3)))
    assert zeros == 0b0101
    assert G.region_balance(0b1100, zeros) == (1, 1) and G.region_balance(0b0001, zeros) == (1, 0)
    assert not G.region_ok(0b0001, G.PARITY, zeros) and G.region_ok(0b1100, G.PARITY, zeros)
    assert G.region_ok(0b1100, G.COLOR, zeros) and not G.region_ok(0b0101, G.COLOR, zeros)
    assert G.region_ok(0b0001, G.NONE, zeros)


def test_pruefung_hoert_beim_ersten_verletzten_gebiet_auf():
    near = G.neighbor_masks(((0, 0), (0, 1), (0, 2), (0, 3)))
    zeros = 0b0101
    assert G.check_free(0b1101, G.PARITY, near, zeros) == (False, 1)    # nur {0} geflutet
    assert G.check_free(0b1100, G.PARITY, near, zeros) == (True, 2)
    assert G.check_free(0b1101, G.NONE, near, zeros) == (True, 0)
    with pytest.raises(ValueError):
        G.check_free(0b1101, "anderes", near, zeros)


def test_gebietspruefung_am_4x4_von_hand(hand):
    none = G.search_with_check(hand, G.NONE)
    parity = G.search_with_check(hand, G.PARITY)
    colour = G.search_with_check(hand, G.COLOR)
    assert (none.nodes, none.cut, none.visits, none.first_cut) == (10, 0, 0, None)
    assert (parity.nodes, parity.cut) == (10, 2)
    assert (colour.nodes, colour.cut, colour.visits, colour.first_cut) == (0, 1, 14, ())
    # das lösbare Gegenstück: alle drei Fassungen finden dieselben 12 Pflasterungen
    twin = mixed_corners(4)
    assert len(tilings_by_enumeration(twin.problem)) == 12
    assert {G.search_with_check(twin, mode).solutions for mode in G.MODES} == {12}


def test_freie_gebiete_fuer_das_bild(hand):
    parts = G.free_regions(hand, ())
    assert len(parts) == 1 and parts[0]["colors"] == (6, 8) and len(parts[0]["cells"]) == 14
    first_cut = G.search_with_check(hand, G.PARITY).first_cut
    assert any(len(p["cells"]) % 2 for p in G.free_regions(hand, first_cut))


# ------------------------------------------------------------------------------------------------------------------ LP

def test_inzidenzmatrix_von_hand():
    matrix = incidence(graph_problem(3, ((0, 1), (1, 2), (0, 2))))
    assert matrix.tolist() == [[1, 0, 1], [1, 1, 0], [0, 1, 1]]


def test_lp_dreieck_halbzahlig_und_ungerader_weg_unzulaessig():
    triangle = lp_status(graph_problem(3, ((0, 1), (1, 2), (0, 2))))
    assert triangle.feasible and classify_vertex(triangle.x) == "halbzahlig"
    assert not lp_status(graph_problem(3, ((0, 1), (1, 2)))).feasible
    assert not lp_status(graph_problem(2, ())).feasible
    assert lp_status(graph_problem(0, ())).feasible


def test_ecken_einordnen():
    assert classify_vertex([0.0, 1.0, 1e-9]) == "ganzzahlig"
    assert classify_vertex([0.0, 0.5, 1.0]) == "halbzahlig"
    assert classify_vertex([1 / 3, 2 / 3]) == "gebrochen"


def test_lp_nur_mit_primaeren_items():
    from vsb_core import Problem

    with pytest.raises(ValueError):
        lp_status(Problem(("a", "b"), 1, ((0, 1),)))


# ------------------------------------------------------------------------------------------------- Kodierung und CDCL

def test_kodierung_2x2_von_hand():
    puzzle = domino(2, 2)
    assert puzzle.problem.n_options == 4
    n, clauses = cnf(puzzle.problem)
    # je Feld eine „mindestens eine“-Klausel; jedes Feld hat 2 Lagen, also eine „nicht beide“-Klausel
    assert n == 4 and len(clauses) == 8
    assert sum(all(lit > 0 for lit in c) for c in clauses) == 4 and sum(all(lit < 0 for lit in c) for c in clauses) == 4


def test_cdcl_findet_eine_pflasterung_und_das_modell_stimmt():
    puzzle = mixed_corners(4)
    n, clauses = cnf(puzzle.problem)
    result = vsb_cdcl.solve(n, clauses, seed=1, noise=True)
    assert result.antwort is True
    assert is_exact_cover(puzzle.problem, [o for o in range(n) if result.modell[o + 1]])


def test_cdcl_am_verstuemmelten_brett_unerfuellbar_und_mit_budget_offen(hand):
    run = run_cdcl(hand.problem, 0)
    assert run.answer is False and run.conflicts >= 1
    assert run_cdcl(mutilated(8).problem, 0, conflict_budget=3).answer is None


def test_zusammenfassung_von_hand():
    runs = [Run(0, False, 5), Run(1, False, 1), Run(2, False, 9), Run(3, False, 3), Run(4, False, 7)]
    s = summarize(runs)
    assert (s.median, s.low, s.high, s.open_runs) == (5, 1, 9, 0)
    assert summarize(runs[:4]).median == 4
    assert summarize(runs + [Run(5, None, 2)]).median is None
    with pytest.raises(ValueError):
        summarize([])
    with pytest.raises(ValueError):
        cdcl_series(mutilated(4).problem, [])


# ------------------------------------------------------------------------------------------------------- Zufallslöcher

def test_ein_brett_ohne_nachbarn_braucht_null_knoten():
    puzzle = domino(2, 3, ((0, 1), (1, 0)))   # (0,0) hat keinen Nachbarn mehr
    result = examine(puzzle, 100)
    assert result == Board(False, True, 0, False)


def test_budget_wird_als_nicht_entschieden_gemeldet():
    result = examine(mutilated(6), 10)
    assert result.aborted and result.nodes == 10


def test_zerlegung_von_hand():
    boards = [Board(False, True, 0, False), Board(False, False, 7, False), Board(False, False, 3, False),
              Board(True, False, 20, False), Board(True, False, 10, False), Board(False, False, 300, True)]
    result = split(boards)
    assert (result.count, result.unsolvable, result.unsolvable_isolated, result.rest_median, result.rest_max) == (6, 3, 1, 7, 7)
    assert (result.solvable, result.solvable_median, result.solvable_max, result.aborted) == (2, 20, 20, 1)
    assert median_upper([]) is None and split([]).rest_max is None


def test_brett_nummer_folgt_demselben_strom():
    rng = SplitMix64(11)
    first = random_holes(6, 3, rng)
    second = random_holes(6, 3, rng)
    assert board_number(6, 3, 11, 0) == first and board_number(6, 3, 11, 1) == second
    series = hole_series(6, 3, 11, 2, 10_000)
    assert len(series) == 2 and series[1] == examine(second, 10_000)


# --------------------------------------------------------------------------------------------------------- kleinster Baum

def test_kleinster_baum_4x4_ist_zehn(hand):
    tree = min_tree(hand.problem)
    assert tree.nodes == 10 and tree.stored > 0


def _naiv(problem):
    """Kleinste Knotenzahl durch Rekursion ohne jeden Speicher."""
    def best(open_items, rest):
        if not open_items:
            return 0
        values = []
        for item in open_items:
            options = [o for o in rest if item in problem.options[o]]
            total = 0
            for o in options:
                used = set(problem.options[o])
                total += 1 + best([i for i in open_items if i not in used],
                                  [q for q in rest if not used & set(problem.options[q])])
            values.append(total)
        return min(values)

    return best(list(range(problem.n_items)), list(range(problem.n_options)))


def test_kleinster_baum_gegen_rekursion_ohne_speicher_auf_kleinen_brettern():
    rng = SplitMix64(2620)
    done = 0
    while done < 60:
        puzzle = domino(4, 3, tuple((r, c) for r in range(4) for c in range(3) if rng.below(100) >= 80))
        if puzzle.problem.n_options == 0 or puzzle.problem.n_items < 2:
            continue
        expected = _naiv(puzzle.problem)
        for upper in (expected, expected + 7, solve(puzzle.problem, rule="first").nodes):
            assert min_tree(puzzle.problem, upper=upper).nodes == expected
        done += 1


def test_kleinster_baum_nie_groesser_als_die_standardregel_und_abbruch():
    puzzle = cut_rectangle(4, 6)
    assert min_tree(puzzle.problem).nodes <= solve(puzzle.problem).nodes
    assert min_tree(puzzle.problem, state_limit=10).nodes is None


def test_listen_nach_laenge_und_leere_liste(hand):
    masks = build_masks(hand.problem)
    lengths = [k for k, _ in option_lists(masks, root_state(masks))]
    assert lengths == sorted(lengths) and lengths[0] == 2
    empty = domino(2, 3, ((0, 1), (1, 0))).problem
    masks = build_masks(empty)
    assert option_lists(masks, root_state(masks)) is None


def test_ohne_felder_eine_loesung_ohne_knoten():
    nothing = domino(1, 1, ((0, 0),)).problem
    assert min_tree(nothing).nodes == 0
