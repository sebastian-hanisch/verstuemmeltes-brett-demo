"""Matching, Hall-Menge und Zertifikat: jede Einheit an Handwerten (4×4 und „zwei Bretter mit Flur“, n = 4)."""

import pytest

import vsb_graph as G
from vsb_board import color, corridor_boards, graph_problem, mixed_corners


def test_augment_schaltet_einen_verbessernden_weg_um():
    # Reihe aus vier Feldern: erst (0,0)-(0,1), dann bekommt (0,2) das Feld (0,1), (0,0) weicht nicht aus
    cells = [(0, 0), (0, 1), (0, 2), (0, 3)]
    partner = {}
    assert G.augment((0, 0), set(cells), partner, set()) and partner == {(0, 1): (0, 0)}
    assert G.augment((0, 2), set(cells), partner, set()) and partner == {(0, 1): (0, 0), (0, 3): (0, 2)}


def test_groesstes_matching_von_hand(hand, corridor4):
    assert len(G.max_matching(hand.cells, 0)) == len(G.max_matching(hand.cells, 1)) == 6
    assert len(G.max_matching(corridor4.cells, 0)) == len(G.max_matching(corridor4.cells, 1)) == 14
    assert not G.has_perfect_matching(hand.cells) and not G.has_perfect_matching(corridor4.cells)
    assert G.has_perfect_matching(mixed_corners(4).cells)
    assert G.has_perfect_matching(())


def test_alternierende_menge_braucht_ein_groesstes_matching():
    cells = [(0, 0), (0, 1)]
    with pytest.raises(ValueError):
        G.alternating_set((0, 0), set(cells), {})


def test_hall_menge_4x4_und_flur(hand, corridor4):
    for puzzle, sizes in ((hand, (7, 6)), (corridor4, (7, 6))):
        witness = G.hall_witness(puzzle.cells)
        assert (len(witness.s), len(witness.neighbors)) == sizes
        # unabhängig: N(S) ist genau die Nachbarmenge
        present = set(puzzle.cells)
        near = {d for r, c in witness.s for d in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if d in present}
        assert near == set(witness.neighbors)
        assert len({color(x) for x in witness.s}) == 1
    assert G.hall_witness(mixed_corners(4).cells) is None


def test_zertifikat_von_hand_flur_n4(corridor4):
    """S = die 8 Felder der häufigeren Farbe im linken Brett; N(S) = die 6 anderen dort und das erste Flurfeld."""
    cells = corridor4.cells
    s = [c for c in cells if c[1] < 4 and color(c) == 1]
    near = {d for r, c in s for d in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if d in set(cells)}
    assert len(s) == 8 and len(near) == 7 and (2, 4) in near
    witness = G.Witness(tuple(s), tuple(near), 1)
    check = G.check_certificate(corridor4.problem, G.hall_weights(cells, witness))
    assert check.valid and check.total == 1 and check.worst == 0
    # das Farbargument sagt hier nichts
    colour = G.check_certificate(corridor4.problem, G.color_weights(cells))
    assert colour.total == 0 and not colour.valid


def test_farbargument_4x4(hand):
    check = G.check_certificate(hand.problem, G.color_weights(hand.cells))
    assert check.valid and check.total == 2 and set(check.option_sums) == {0}


def test_ungueltige_gewichte_werden_abgelehnt(hand):
    y = [1] * hand.problem.n_items           # jede Option hat dann y^T a = 2 > 0
    check = G.check_certificate(hand.problem, y)
    assert not check.valid and check.worst == 2
    assert not G.check_certificate(hand.problem, [0] * hand.problem.n_items).valid   # Summe nicht positiv
    with pytest.raises(ValueError):
        G.check_certificate(hand.problem, [0])


def test_zertifikat_nur_ohne_sekundaere_items():
    from vsb_core import Problem

    with pytest.raises(ValueError):
        G.check_certificate(Problem(("a", "b"), 1, ((0, 1),)), [0, 0])


def test_ein_feld_ohne_nachbarn_gibt_eine_leere_nachbarmenge():
    cells = [(0, 0), (0, 1), (2, 2), (2, 4)]
    witness = G.hall_witness(cells)
    assert len(witness.s) == 1 and witness.neighbors == ()
    problem = graph_problem(4, ((0, 1),))
    assert G.check_certificate(problem, G.hall_weights(cells, witness)).valid


def test_hall_menge_auf_den_groesseren_flurbrettern():
    for n, sizes in ((6, (17, 16)), (8, (31, 30))):
        witness = G.hall_witness(corridor_boards(n).cells)
        assert (len(witness.s), len(witness.neighbors)) == sizes
