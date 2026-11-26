"""Die Suche am Brett: tiefste Teilpflasterung, Zufallswahl statt kürzester Liste und das Zählen mit Gedächtnis.
Alles baut auf den Einheiten von `vsb_core` auf (nur Standardbibliothek)."""

from __future__ import annotations

from dataclasses import dataclass

from vsb_core import (Problem, apply_option, build_masks, candidates, choose_item, is_solved, open_items, resolve_rule,
                      root_state, Counter, Stop)
from vsb_rng import SplitMix64


# --------------------------------------------------------------------------------------------- tiefste Teilpflasterung

@dataclass(frozen=True)
class Deepest:
    """Die erste Teilauswahl mit den meisten gesetzten Optionen, in Besuchsreihenfolge."""

    depth: int
    chosen: tuple             # ihre Optionen in Setzreihenfolge
    state_number: int         # Nummer des Zustands (Wurzel = 1), in dem sie zum ersten Mal entsteht
    count: int                # so viele Zustände haben diese Tiefe (nach der ganzen Suche)
    nodes: int                # Knoten der ganzen Suche
    solutions: int
    aborted: bool


def deepest_partial(problem: Problem, rule="smallest", node_budget: int | None = None) -> Deepest:
    """Dieselbe Suche wie `vsb_core.solve`, merkt sich dazu die erste tiefste Teilauswahl."""
    masks = build_masks(problem)
    choose = resolve_rule(rule)
    counter = Counter(node_budget)
    chosen: list[int] = []
    best = [0, (), 1, 0]          # Tiefe, Auswahl, Zustandsnummer, Zahl der Zustände dieser Tiefe

    def visit(state) -> None:
        depth = len(chosen)
        if depth > best[0]:
            best[0], best[1], best[2], best[3] = depth, tuple(chosen), counter.nodes + 1, 1
        elif depth == best[0]:
            best[3] += 1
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
            visit(apply_option(masks, state, option))
            chosen.pop()

    try:
        visit(root_state(masks))
    except Stop:
        pass
    return Deepest(best[0], best[1], best[2], best[3], counter.nodes, counter.solutions, counter.aborted)


# ------------------------------------------------------------------------------------------------ Zufall statt Regel

def random_item_rule(rng: SplitMix64):
    """Wahlregel „zufälliges offenes Item“: je Zustand eines der offenen primären Items, gleichverteilt (keine Rücksicht
    auf die Länge seiner Liste)."""

    def rule(masks, state, allowed):
        items = []
        mask = allowed
        while mask:
            low = mask & -mask
            items.append(low.bit_length() - 1)
            mask ^= low
        item = items[rng.below(len(items))]
        return item, (masks.lists[item] & state.active).bit_count()

    return rule


# ------------------------------------------------------------------------------------------------ Zählen mit Gedächtnis

@dataclass(frozen=True)
class MemoResult:
    """Zählen mit Merkspeicher. `nodes` = gesetzte Optionen ohne Wurzel; `states` = gemerkte Zustände (Mengen belegter
    Items mit gezählter Lösungszahl, die Wurzel eingeschlossen, gelöste Zustände nicht); `dead_states` davon mit 0."""

    solutions: int
    nodes: int
    states: int
    dead_states: int
    aborted: bool


def memo_count(problem: Problem, rule="smallest", state_limit: int | None = None) -> MemoResult:
    """Algorithmus X, der je Menge belegter Items die Zahl der Lösungen darunter merkt. Ohne sekundäre Items bestimmt diese
    Menge die Restaufgabe, deshalb wird nur dann gemerkt, sonst `ValueError`."""
    if problem.n_primary != problem.n_items:
        raise ValueError("gemerkt wird nur ohne sekundäre Items")
    masks = build_masks(problem)
    choose = resolve_rule(rule)
    store: dict[int, int] = {}
    nodes = 0

    def visit(state) -> int:
        nonlocal nodes
        if not open_items(masks, state):
            return 1
        hit = store.get(state.covered)
        if hit is not None:
            return hit
        item, length = choose_item(masks, state, choose)
        total = 0
        if length:
            for option in candidates(masks, state, item):
                nodes += 1
                total += visit(apply_option(masks, state, option))
        store[state.covered] = total
        if state_limit is not None and len(store) > state_limit:
            raise Stop
        return total

    try:
        solutions = visit(root_state(masks))
        aborted = False
    except Stop:
        solutions, aborted = 0, True
    dead = sum(1 for value in store.values() if value == 0)
    return MemoResult(solutions, nodes, len(store), dead, aborted)
