"""Die Läufe der App, auch für die eingefrorenen Tabellen (`tools/vsb_make_tables.py`). Jede Funktion gibt nur JSON-taugliche
Werte zurück (Zahlen, Texte, Listen), damit gerechnete und gelesene Werte dieselbe Form haben."""

from __future__ import annotations

import vsb_constants as C
from vsb_board import (color_counts, corridor_boards, cut_rectangle, isolated_cells, mixed_corners, mutilated,
                       renumbered)
from vsb_core import (apply_option, build_masks, candidates, choose_item, classify, is_exact_cover, is_solved, root_state,
                      solve)
from vsb_graph import check_certificate, color_weights, hall_weights, hall_witness, max_matching
from vsb_holes import board_number, hole_series, split
from vsb_lp import classify_vertex, lp_status
from vsb_mintree import min_tree
from vsb_region import MODES, search_with_check
from vsb_rng import SplitMix64
from vsb_sat import cdcl_series
from vsb_search import deepest_partial, memo_count, random_item_rule


# ------------------------------------------------------------------------------------------------------------- Experiment 1

def numbering_puzzle(n: int, numbering: str, seed: int):
    puzzle = mutilated(n)
    return puzzle if numbering == "spalten" else renumbered(puzzle, seed)


def search_values(puzzle, node_budget: int | None = None) -> dict:
    """Vollständige Suche mit der Standardregel samt der ersten tiefsten Teilpflasterung."""
    deep = deepest_partial(puzzle.problem, node_budget=node_budget)
    return {"nodes": deep.nodes, "solutions": deep.solutions, "aborted": deep.aborted, "depth": deep.depth,
            "state": deep.state_number, "states_at_depth": deep.count, "chosen": list(deep.chosen)}


def path_steps(puzzle, chosen) -> list[dict]:
    """Der Weg vom Start zu einer Teilpflasterung: je Zwischenstand (0 bis len(chosen) Steine) die belegten Items, das
    Feld, das die Standardregel dort wählt, die Länge seiner Liste und der Fall (None, wenn alle Felder belegt sind)."""
    masks = build_masks(puzzle.problem)
    state = root_state(masks)
    out = []
    for k in range(len(chosen) + 1):
        if is_solved(masks, state):
            out.append({"covered": state.covered, "item": None, "length": None, "kind": None, "options": []})
        else:
            item, length = choose_item(masks, state)
            options = list(candidates(masks, state, item))
            out.append({"covered": state.covered, "item": item, "length": length, "kind": classify(length),
                        "options": options})
        if k < len(chosen):
            if chosen[k] not in out[-1]["options"]:
                raise ValueError("der Weg folgt nicht der Standardregel")
            state = apply_option(masks, state, chosen[k])
    return out


def numbering_row(n: int, seed: int, with_board: bool = True) -> dict:
    values = search_values(renumbered(mutilated(n), seed))
    if not with_board:
        values.pop("chosen")
    return values


def random_item_row(seed: int) -> dict:
    """6×6, in jedem Zustand ein zufälliges offenes Item statt der kürzesten Liste."""
    result = solve(mutilated(6).problem, rule=random_item_rule(SplitMix64(seed)), node_budget=C.RANDOM_ITEM_BUDGET)
    return {"seed": seed, "nodes": result.nodes, "aborted": result.aborted, "solutions": result.solutions}


# ------------------------------------------------------------------------------------------------------------- Experiment 2

def plain_row(n: int, node_budget: int | None = None) -> dict:
    result = solve(mutilated(n).problem, node_budget=node_budget)
    return {"nodes": result.nodes, "solutions": result.solutions, "aborted": result.aborted, "depth": result.max_depth}


def memo_row(puzzle, rule: str = "smallest") -> dict:
    result = memo_count(puzzle.problem, rule)
    return {"nodes": result.nodes, "states": result.states, "dead": result.dead_states, "solutions": result.solutions,
            "aborted": result.aborted}


def cdcl_row(puzzle) -> dict:
    summary = cdcl_series(puzzle.problem, C.CDCL_SEEDS)
    return {"conflicts": [run.conflicts for run in summary.runs],
            "unsat": sum(run.answer is False for run in summary.runs), "median": summary.median,
            "low": summary.low, "high": summary.high}


# ------------------------------------------------------------------------------------------------------------- Experiment 3

def first_hole_board(n: int, k: int, seed: int, with_isolated: bool, count: int = C.HOLE_ROW_COUNT):
    """Das erste unlösbare Brett der Folge mit (oder ohne) ein Feld ohne Nachbarn: (Nummer ab 0, Brett) oder None."""
    boards = hole_series(n, k, seed, count, C.HOLE_BUDGET)
    for number, board in enumerate(boards):
        if not board.solvable and not board.aborted and board.isolated == with_isolated:
            return number, board_number(n, k, seed, number)
    return None


def board_for(key: str):
    """Das Brett zu einem Schlüssel aus Experiment 3 oder 5."""
    if key in C.E3_HOLE_PICKS:
        n, k = C.E3_HOLE_SETTING
        found = first_hole_board(n, k, C.hole_row_seed(n, k), C.E3_HOLE_PICKS[key])
        if found is None:
            raise LookupError(f"kein passendes Brett für {key}")
        return found[1]
    kind, size = key[0], int(key[1:])
    if kind == "v":
        return mutilated(size)
    if kind == "f":
        return corridor_boards(size)
    if kind == "k":
        return corridor_boards(size, balanced_each=True)
    if kind == "m":
        return mixed_corners(size)
    raise KeyError(key)


def certificate_values(puzzle) -> dict:
    """Farbzahlen, Matching, Hall-Menge, ganzzahlige Prüfung beider Gewichte und der LP-Status."""
    cells = puzzle.cells
    zeros, ones = color_counts(cells)
    matching = len(max_matching(cells, 0))
    witness = hall_witness(cells)
    color_check = check_certificate(puzzle.problem, color_weights(cells))
    lp = lp_status(puzzle.problem)
    out = {"cells": len(cells), "options": puzzle.problem.n_options, "colors": [zeros, ones], "matching": matching,
           "solvable": 2 * matching == len(cells), "isolated": len(isolated_cells(cells)),
           "color_valid": color_check.valid, "color_total": color_check.total, "color_worst": color_check.worst,
           "lp_feasible": lp.feasible, "lp_vertex": classify_vertex(lp.x) if lp.feasible else None, "hall": None}
    if witness is not None:
        check = check_certificate(puzzle.problem, hall_weights(cells, witness))
        out["hall"] = {"s": [list(c) for c in witness.s], "n": [list(c) for c in witness.neighbors],
                       "total": check.total, "worst": check.worst, "valid": check.valid,
                       "zero_options": sum(v == 0 for v in check.option_sums),
                       "negative_options": sum(v < 0 for v in check.option_sums)}
    return out


# ------------------------------------------------------------------------------------------------------------- Experiment 4

def hole_values(n: int, k: int, seed: int, count: int) -> dict:
    boards = hole_series(n, k, seed, count, C.HOLE_BUDGET)
    return {"split": split(boards)._asdict(),
            "unsolvable_nodes": [b.nodes for b in boards if not b.solvable and not b.aborted and not b.isolated],
            "isolated_nodes": [b.nodes for b in boards if not b.solvable and not b.aborted and b.isolated],
            "solvable_nodes": [b.nodes for b in boards if b.solvable and not b.aborted]}


def hole_table() -> list[dict]:
    return [{"n": n, "k": k, "seed": C.hole_row_seed(n, k),
             **hole_values(n, k, C.hole_row_seed(n, k), C.HOLE_ROW_COUNT)["split"]} for n, k in C.HOLE_ROWS]


# ------------------------------------------------------------------------------------------------------------- Experiment 5

def region_values(key: str) -> dict:
    """Alle drei Fassungen auf einem Brett."""
    puzzle = board_for(key)
    out = {}
    for mode in MODES:
        result = search_with_check(puzzle, mode)
        out[mode] = {"nodes": result.nodes, "solutions": result.solutions, "cut": result.cut, "visits": result.visits,
                     "aborted": result.aborted,
                     "first_cut": None if result.first_cut is None else list(result.first_cut)}
    return out


# --------------------------------------------------------------------------------------------- Zusatzmessungen (Tabellen)

def corridor_row(n: int) -> dict:
    """Zwei Bretter mit Flur: Standardregel, feste Item-Folge, Gedächtnis mit beiden Regeln, CDCL."""
    puzzle = corridor_boards(n)
    first = solve(puzzle.problem, rule="first", node_budget=C.FIRST_RULE_BUDGET)
    return {"certificate": certificate_values(puzzle), "search": solve(puzzle.problem).nodes,
            "first": {"nodes": first.nodes, "aborted": first.aborted}, "memo": memo_row(puzzle),
            "memo_first": memo_row(puzzle, "first"), "cdcl": cdcl_row(puzzle)}


def solvable_row(puzzle) -> dict:
    """Ein lösbares Brett: Knoten bis zur ersten Lösung (beide Regeln) und alle Lösungen mit Gedächtnis gezählt."""
    smallest = solve(puzzle.problem, first_only=True, store_limit=1)
    first = solve(puzzle.problem, rule="first", first_only=True)
    assert is_exact_cover(puzzle.problem, smallest.found[0])
    return {"cells": puzzle.problem.n_items, "first_solution_smallest": smallest.nodes,
            "first_solution_first": first.nodes, "memo": memo_row(puzzle)}


def split_corridor_row(n: int) -> dict:
    """Dieselben Bretter ohne Flur (zwei getrennte Teile)."""
    puzzle = corridor_boards(n, corridor=False)
    return {"cells": puzzle.problem.n_items, "search": solve(puzzle.problem).nodes}


def mixed_all_nodes(n: int) -> int:
    """Alle Lösungen ohne Gedächtnis (nur kleine Bretter)."""
    return solve(mixed_corners(n).problem).nodes


def min_tree_row(rows: int, cols: int) -> dict:
    puzzle = cut_rectangle(rows, cols)
    result = solve(puzzle.problem)
    memo = memo_count(puzzle.problem)
    tree = min_tree(puzzle.problem, upper=result.nodes)
    return {"rows": rows, "cols": cols, "cells": puzzle.problem.n_items, "search": result.nodes,
            "solutions": result.solutions, "min": tree.nodes, "stored": tree.stored,
            "memo_nodes": memo.nodes, "memo_states": memo.states}


def narrow_row(rows: int, cols: int) -> dict:
    puzzle = cut_rectangle(rows, cols)
    result = solve(puzzle.problem)
    memo = memo_count(puzzle.problem)
    return {"rows": rows, "cols": cols, "search": result.nodes, "solutions": result.solutions,
            "memo_nodes": memo.nodes, "memo_states": memo.states}
