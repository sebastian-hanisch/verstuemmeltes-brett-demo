"""Orakel: unabhängige Rechenwege gegen Suche, Merken, Gebietsprüfung, Matching, Zertifikat und LP.

Referenzen: Aufzählung aller Teilmengen, eine eigene Suche auf Python-Mengen direkt auf den Feldern, networkx
(Hopcroft-Karp) als zweites Matching und für nicht bipartite Graphen ein Matching im bipartiten Doppelgraphen."""

from itertools import combinations

import networkx as nx
import pytest

from conftest import adjacency, board_cells, set_search, tilings_by_enumeration
from vsb_board import color, graph_problem, random_holes
from vsb_core import is_exact_cover, solve
from vsb_graph import check_certificate, color_weights, hall_weights, hall_witness, has_perfect_matching, max_matching
from vsb_instanzen import domino
from vsb_lp import classify_vertex, lp_status
from vsb_region import MODES, search_with_check
from vsb_rng import SplitMix64
from vsb_search import memo_count


def small_boards(count=150, seed=2600):
    """Zufällige Teilbretter des 4×4 (jedes Feld mit 75 % vorhanden), höchstens 18 Dominolagen."""
    rng = SplitMix64(seed)
    out = []
    while len(out) < count:
        removed = tuple((r, c) for c in range(4) for r in range(4) if rng.below(100) >= 75)
        puzzle = domino(4, 4, removed)
        if puzzle.problem.n_items >= 2 and puzzle.problem.n_options <= 18:
            out.append(puzzle)
    return out


BOARDS = small_boards()


def test_die_probe_hat_beide_sorten_und_unloesbare_mit_ausgeglichenen_farben():
    solvable = [bool(tilings_by_enumeration(p.problem)) for p in BOARDS]
    balanced_dead = [p for p, s in zip(BOARDS, solvable)
                     if not s and 2 * sum(color(x) for x in p.cells) == len(p.cells)]
    assert any(solvable) and not all(solvable) and balanced_dead


def test_suche_merken_und_gebietspruefung_gegen_alle_teilmengen():
    for puzzle in BOARDS:
        expected = {frozenset(s) for s in tilings_by_enumeration(puzzle.problem)}
        for rule in ("smallest", "first"):
            result = solve(puzzle.problem, rule=rule, store_limit=None)
            assert {frozenset(s) for s in result.found} == expected
            assert all(is_exact_cover(puzzle.problem, s) for s in result.found)
            assert memo_count(puzzle.problem, rule).solutions == len(expected)
        for mode in MODES:
            assert search_with_check(puzzle, mode).solutions == len(expected)


def test_knotenzahlen_gegen_eine_suche_auf_mengen():
    for puzzle in BOARDS:
        for rule in ("smallest", "first"):
            nodes, solutions = set_search(list(puzzle.cells), rule)
            result = solve(puzzle.problem, rule=rule)
            assert (result.nodes, result.solutions) == (nodes, solutions)
        assert search_with_check(puzzle, "keine").nodes == set_search(list(puzzle.cells))[0]


def test_matching_lp_und_zertifikat_gegen_alle_teilmengen():
    for puzzle in BOARDS:
        solvable = bool(tilings_by_enumeration(puzzle.problem))
        assert has_perfect_matching(puzzle.cells) == solvable
        lp = lp_status(puzzle.problem)
        assert lp.feasible == solvable, "bipartit: LP zulässig genau dann, wenn lösbar"
        witness = hall_witness(puzzle.cells)
        if solvable:
            assert witness is None and classify_vertex(lp.x) == "ganzzahlig"
        else:
            # Zeuge unabhängig nachrechnen: Nachbarmenge aus eigener Nachbarschaft
            near = adjacency(list(puzzle.cells))
            neighbours = {d for x in witness.s for d in near[x]}
            assert neighbours == set(witness.neighbors) and len(neighbours) < len(witness.s)
            assert check_certificate(puzzle.problem, hall_weights(puzzle.cells, witness)).valid
        colour = check_certificate(puzzle.problem, color_weights(puzzle.cells))
        assert colour.worst == 0
        assert colour.valid == (2 * sum(color(x) for x in puzzle.cells) != len(puzzle.cells))


def _nx_matching(cells):
    near = adjacency(list(cells))
    graph = nx.Graph()
    top = [x for x in cells if color(x) == 0]
    graph.add_nodes_from(cells)
    graph.add_edges_from((x, d) for x in top for d in near[x])
    return len(nx.bipartite.hopcroft_karp_matching(graph, top_nodes=top)) // 2


def test_groesstes_matching_gegen_networkx_auf_groesseren_brettern():
    rng = SplitMix64(77)
    for case in range(80):
        n, k = (6, 1 + case % 6) if case % 2 else (8, 1 + case % 8)
        puzzle = random_holes(n, k, rng)
        size = _nx_matching(puzzle.cells)
        assert len(max_matching(puzzle.cells, 0)) == size == len(max_matching(puzzle.cells, 1))
        witness = hall_witness(puzzle.cells)
        assert (witness is None) == (2 * size == len(puzzle.cells))
        if witness is not None:
            assert len(witness.s) - len(witness.neighbors) == 1
            assert check_certificate(puzzle.problem, hall_weights(puzzle.cells, witness)).valid


# ---------------------------------------------------------------------------------- nicht bipartit: wo die LP bricht

def _connected(n, edges):
    seen, stack = {0}, [0]
    while stack:
        u = stack.pop()
        for a, b in edges:
            for x, y in ((a, b), (b, a)):
                if x == u and y not in seen:
                    seen.add(y)
                    stack.append(y)
    return len(seen) == n


def _perfect_matching(vertices, edges):
    if not vertices:
        return True
    u = min(vertices)
    return any(_perfect_matching(vertices - {a, b}, edges) for a, b in edges
               if (a == u and b in vertices) or (b == u and a in vertices))


def _fractional_matching_by_double_cover(n, edges):
    """Eine perfekte gebrochene Paarung gibt es genau dann, wenn der bipartite Doppelgraph (u links, v rechts für jede
    Kante in beide Richtungen) ein perfektes Matching hat. Ohne LP gerechnet."""
    graph = nx.Graph()
    left = [("l", i) for i in range(n)]
    graph.add_nodes_from(left)
    graph.add_nodes_from(("r", i) for i in range(n))
    for a, b in edges:
        graph.add_edge(("l", a), ("r", b))
        graph.add_edge(("l", b), ("r", a))
    return len(nx.bipartite.hopcroft_karp_matching(graph, top_nodes=left)) == 2 * n


def test_lp_status_auf_zufaelligen_graphen_gegen_den_doppelgraphen():
    rng = SplitMix64(31)
    seen = set()
    for _ in range(150):
        n = 3 + rng.below(6)
        pairs = list(combinations(range(n), 2))
        edges = [p for p in pairs if rng.below(100) < 40]
        if not edges:
            continue
        problem = graph_problem(n, edges)
        fractional = _fractional_matching_by_double_cover(n, edges)
        assert lp_status(problem).feasible == fractional
        integral = _perfect_matching(frozenset(range(n)), edges)
        assert (solve(problem).solutions > 0) == integral
        seen.add((fractional, integral))
    assert seen == {(False, False), (True, False), (True, True)}


@pytest.mark.parametrize("n,count", [(4, 38), (6, 26704)])
def test_kein_zusammenhaengender_graph_mit_4_oder_6_ecken_hat_eine_luecke(n, count):
    pairs = list(combinations(range(n), 2))
    connected = gaps = 0
    for mask in range(1, 1 << len(pairs)):
        edges = [p for k, p in enumerate(pairs) if mask >> k & 1]
        if len(edges) < n - 1 or not _connected(n, edges):
            continue
        connected += 1
        if not _perfect_matching(frozenset(range(n)), edges) and _fractional_matching_by_double_cover(n, edges):
            gaps += 1
    assert (connected, gaps) == (count, 0)


def test_brett_zellen_der_referenz_stimmen_mit_dem_aufgabenbauer():
    for rows, cols, removed in ((4, 4, ((0, 0), (3, 3))), (5, 6, ((0, 0), (4, 4)))):
        assert tuple(board_cells(rows, cols, removed)) == domino(rows, cols, removed).cells
