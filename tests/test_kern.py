"""Der kopierte Kern am 4×4-Brett von Hand, dazu die eigenen Einheiten der Suche."""

import pytest

from vsb_board import mutilated, mixed_corners
from vsb_core import BRANCH, DEAD, FORCED, build_masks, choose_item, root_state, solve, trace, trace_steps
from vsb_rng import SplitMix64
from vsb_search import deepest_partial, memo_count, random_item_rule


def test_wurzel_waehlt_feld_mit_liste_zwei(hand):
    masks = build_masks(hand.problem)
    item, length = choose_item(masks, root_state(masks), "smallest")
    assert (hand.cells[item], length) == ((1, 0), 2)


def test_der_baum_von_hand_zehn_knoten_zwei_sackgassen(hand):
    result = solve(hand.problem)
    assert (result.nodes, result.dead_ends, result.branchings, result.forced, result.solutions) == (10, 2, 1, 8, 0)
    record = trace(hand.problem)
    root = record.frames[0]
    assert root.kind == BRANCH and len(root.options) == 2
    # ein Ast mit 6, einer mit 4 Knoten; dahinter nur erzwungene Züge
    starts = [f.number for f in record.frames if f.parent == 1]
    assert [starts[1] - starts[0], len(record.frames) + 1 - starts[1]] == [6, 4]
    assert all(f.kind in (FORCED, DEAD) for f in record.frames[1:])
    steps = trace_steps(record)
    assert sum(s.option is not None for s in steps) == 10 and sum(s.kind == DEAD for s in steps) == 2


def test_tiefste_teilpflasterung_von_hand(hand):
    deep = deepest_partial(hand.problem)
    assert (deep.depth, deep.state_number, deep.nodes, deep.solutions, deep.aborted) == (6, 7, 10, 0, False)
    assert len(deep.chosen) == 6
    used = [i for o in deep.chosen for i in hand.problem.options[o]]
    assert len(set(used)) == 12


def test_tiefste_teilpflasterung_bei_loesbarem_brett_ist_voll():
    puzzle = mixed_corners(4)
    deep = deepest_partial(puzzle.problem)
    assert deep.depth == 7 and deep.solutions == 12 and deep.count == 12


def test_budget_meldet_abbruch(hand):
    deep = deepest_partial(hand.problem, node_budget=3)
    assert deep.aborted and deep.nodes == 3


def test_zufaelliges_offenes_feld_ist_reproduzierbar_und_waehlt_nur_offene():
    puzzle = mutilated(4)
    a = solve(puzzle.problem, rule=random_item_rule(SplitMix64(4)))
    b = solve(puzzle.problem, rule=random_item_rule(SplitMix64(4)))
    assert a.nodes == b.nodes and a.solutions == 0
    masks = build_masks(puzzle.problem)
    rule = random_item_rule(SplitMix64(1))
    allowed = 0b1010
    for _ in range(20):
        item, length = rule(masks, root_state(masks), allowed)
        assert item in (1, 3) and length == (masks.lists[item]).bit_count()
    sizes = {solve(puzzle.problem, rule=random_item_rule(SplitMix64(s))).nodes for s in range(10)}
    assert len(sizes) > 1  # die Regel wirkt


def test_merken_am_4x4_zehn_knoten_elf_zustaende(hand):
    memo = memo_count(hand.problem)
    assert (memo.nodes, memo.states, memo.dead_states, memo.solutions, memo.aborted) == (10, 11, 11, 0, False)


def test_merken_zaehlt_wie_die_suche_und_spart_knoten():
    puzzle = mixed_corners(6)
    memo = memo_count(puzzle.problem)
    plain = solve(puzzle.problem)
    assert memo.solutions == plain.solutions == 1624
    assert memo.nodes < plain.nodes and memo.dead_states < memo.states


def test_merken_mit_voller_zustandsgrenze_bricht_ab():
    memo = memo_count(mutilated(6).problem, state_limit=5)
    assert memo.aborted and memo.states == 6


def test_merken_nur_ohne_sekundaere_items():
    from vsb_instanzen import queens

    with pytest.raises(ValueError):
        memo_count(queens(4).problem)
