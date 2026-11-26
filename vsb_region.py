"""Eine Zusatzprüfung in der Suche: Nach jeder gesetzten Option (und einmal am Start) werden die freien Felder in
zusammenhängende Gebiete zerlegt. **Parität** verlangt in jedem Gebiet eine gerade Feldzahl, **Farbe** gleich viele Felder
beider Farben. Beides sind notwendige Bedingungen, die Lösungszahl bleibt also gleich. Nur Standardbibliothek.

Eigene Zähleinheit **Prüf-Feldbesuche** = beim Fluten aufgenommene Felder; sie wird nie mit Knoten verrechnet."""

from __future__ import annotations

from dataclasses import dataclass

from vsb_board import color, neighbors
from vsb_core import (Counter, Stop, apply_option, build_masks, candidates, choose_item, is_solved, resolve_rule,
                      root_state, bits)
from vsb_instanzen import Puzzle

NONE, PARITY, COLOR = "keine", "paritaet", "farbe"
MODES = (NONE, PARITY, COLOR)


def neighbor_masks(cells) -> tuple[int, ...]:
    """Je Item die Bitmaske seiner Nachbarfelder."""
    number = {cell: i for i, cell in enumerate(cells)}
    present = set(number)
    return tuple(sum(1 << number[other] for other in neighbors(cell, present)) for cell in cells)


def color_mask(cells) -> int:
    """Die Felder der Farbe 0 als Bitmaske."""
    return sum(1 << i for i, cell in enumerate(cells) if color(cell) == 0)


def flood(start: int, free: int, near) -> tuple[int, int]:
    """Das Gebiet um das Feld mit Bit `start` innerhalb von `free`: (Gebiet als Bitmaske, besuchte Felder)."""
    region = edge = start
    visits = 0
    while edge:
        low = edge & -edge
        edge ^= low
        visits += 1
        new = near[low.bit_length() - 1] & free & ~region
        region |= new
        edge |= new
    return region, visits


def components(free: int, near) -> list[int]:
    """Alle Gebiete der freien Felder, nach ihrem kleinsten Item."""
    out = []
    while free:
        region, _ = flood(free & -free, free, near)
        out.append(region)
        free &= ~region
    return out


def region_balance(region: int, zeros: int) -> tuple[int, int]:
    """Felder je Farbe (0, 1) eines Gebiets."""
    size = region.bit_count()
    first = (region & zeros).bit_count()
    return first, size - first


def region_ok(region: int, mode: str, zeros: int) -> bool:
    """Erfüllt ein Gebiet die Bedingung der Prüfung?"""
    if mode == PARITY:
        return region.bit_count() % 2 == 0
    if mode == COLOR:
        first, second = region_balance(region, zeros)
        return first == second
    return True


def check_free(free: int, mode: str, near, zeros: int) -> tuple[bool, int]:
    """Prüft die freien Felder Gebiet für Gebiet und hört beim ersten verletzten auf: (bestanden, besuchte Felder)."""
    if mode == NONE:
        return True, 0
    if mode not in MODES:
        raise ValueError(f"unbekannte Prüfung {mode}")
    visits = 0
    while free:
        region, seen = flood(free & -free, free, near)
        visits += seen
        if not region_ok(region, mode, zeros):
            return False, visits
        free &= ~region
    return True, visits


@dataclass(frozen=True)
class RegionResult:
    nodes: int
    solutions: int
    cut: int                      # abgeschnittene Teilbäume (die Prüfung schlug fehl), Start eingeschlossen
    visits: int                   # Prüf-Feldbesuche
    aborted: bool
    first_cut: tuple | None       # gesetzte Optionen beim ersten Abschneiden (() = schon am Start), None: nie


def search_with_check(puzzle: Puzzle, mode: str = NONE, node_budget: int | None = None, rule="smallest") -> RegionResult:
    """Algorithmus X mit der Gebietsprüfung; eine Option, nach der die Prüfung fehlschlägt, zählt als Knoten, ihr Teilbaum
    wird nicht durchsucht."""
    problem = puzzle.problem
    cells = puzzle.cells
    masks = build_masks(problem)
    choose = resolve_rule(rule)
    near = neighbor_masks(cells)
    zeros = color_mask(cells)
    all_cells = (1 << problem.n_items) - 1
    counter = Counter(node_budget)
    chosen: list[int] = []
    totals = [0, 0]               # abgeschnitten, Feldbesuche
    first_cut: list = []

    def passes(covered: int) -> bool:
        ok, visits = check_free(all_cells & ~covered, mode, near, zeros)
        totals[1] += visits
        if not ok:
            totals[0] += 1
            if not first_cut:
                first_cut.append(tuple(chosen))
        return ok

    def visit(state) -> None:
        if is_solved(masks, state):
            counter.solution(chosen)
            return
        item, length = choose_item(masks, state, choose)
        counter.state(length)
        if not length:
            return
        for option in candidates(masks, state, item):
            counter.node(len(chosen) + 1)
            chosen.append(option)
            after = apply_option(masks, state, option)
            if passes(after.covered):
                visit(after)
            chosen.pop()

    try:
        if passes(0):
            visit(root_state(masks))
    except Stop:
        pass
    return RegionResult(counter.nodes, counter.solutions, totals[0], totals[1], counter.aborted,
                        first_cut[0] if first_cut else None)


def free_regions(puzzle: Puzzle, chosen) -> list[dict]:
    """Die Gebiete der freien Felder nach den Optionen `chosen`: je Gebiet Felder und Feldzahl je Farbe (für das Bild)."""
    covered = 0
    for option in chosen:
        for item in puzzle.problem.options[option]:
            covered |= 1 << item
    near = neighbor_masks(puzzle.cells)
    zeros = color_mask(puzzle.cells)
    out = []
    for region in components(((1 << puzzle.problem.n_items) - 1) & ~covered, near):
        first, second = region_balance(region, zeros)
        out.append({"cells": tuple(puzzle.cells[i] for i in bits(region)), "colors": (first, second)})
    return out
