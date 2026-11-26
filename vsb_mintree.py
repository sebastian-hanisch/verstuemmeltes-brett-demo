"""Der kleinstmögliche Suchbaum von Algorithmus X: die kleinste Knotenzahl, wenn an JEDEM Zustand das beste offene Item
gewählt werden darf (Optionen eines Items werden alle probiert, ohne Gedächtnis gezählt). Nur Standardbibliothek.

Gerechnet wird mit Branch-and-Bound über die Menge belegter Items: je Menge wird entweder der exakte Wert oder eine
bewiesene untere Schranke gespeichert. Der Speicher dient nur dieser Rechnung; der gezählte Baum hat keinen. Nur für kleine
Bretter (die Zahl der Mengen wächst schnell)."""

from __future__ import annotations

from typing import NamedTuple

from vsb_core import Problem, apply_option, build_masks, is_solved, open_items, root_state, solve, State


class _Full(Exception):
    pass


class MinTree(NamedTuple):
    nodes: int | None        # kleinste Knotenzahl; None: abgebrochen
    stored: int              # gespeicherte Mengen


def option_lists(masks, state: State) -> list[tuple[int, int]] | None:
    """Je offenem Item (Länge der Liste, Bitmaske seiner wählbaren Optionen), kürzeste zuerst; None, wenn eine Liste leer
    ist (dann braucht dieser Zustand keinen weiteren Knoten)."""
    out = []
    rest = open_items(masks, state)
    while rest:
        low = rest & -rest
        rest ^= low
        mask = masks.lists[low.bit_length() - 1] & state.active
        if not mask:
            return None
        out.append((mask.bit_count(), mask))
    out.sort()
    return out


def min_tree(problem: Problem, upper: int | None = None, state_limit: int = 3_000_000) -> MinTree:
    """Kleinste Knotenzahl; `upper` ist die Größe eines bekannten Baums (Standard: die der Standardregel)."""
    masks = build_masks(problem)
    if upper is None:
        upper = solve(problem).nodes
    exact: dict[int, int] = {}
    lower: dict[int, int] = {}

    def best_below(state: State, limit: int) -> int:
        """Exakter Wert, falls er < limit ist, sonst eine untere Schranke >= limit."""
        if is_solved(masks, state):
            return 0
        key = state.covered
        if key in exact:
            return exact[key]
        known = lower.get(key, 0)
        if known >= limit:
            return known
        if len(exact) + len(lower) > state_limit:
            raise _Full
        lists = option_lists(masks, state)
        if lists is None:
            exact[key] = 0
            return 0
        best = limit
        for length, mask in lists:
            if length >= best:
                break
            total, rest = 0, length
            while mask:
                low = mask & -mask
                mask ^= low
                rest -= 1
                # jede noch folgende Option kostet mindestens einen Knoten
                total += 1 + best_below(apply_option(masks, state, low.bit_length() - 1), best - total - 1 - rest)
                if total + rest >= best:
                    break
            else:
                best = min(best, total)
        if best < limit:
            exact[key] = best
        else:
            lower[key] = max(known, limit)
        return best

    try:
        value = best_below(root_state(masks), upper + 1)
    except _Full:
        return MinTree(None, len(exact) + len(lower))
    return MinTree(value, len(exact) + len(lower))
