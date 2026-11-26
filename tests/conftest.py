"""Gemeinsame Fixtures und unabhängige Referenzen (nur für die Tests).

Die Mini-Instanz ist das 4×4-Brett ohne die Ecken oben links und unten rechts (DEMO-PLAYBOOK §1b): 14 Felder, 20
Dominolagen, 6 Felder der Farbe 0 und 8 der Farbe 1, keine Pflasterung. Zweite Mini-Instanz sind die „zwei Bretter mit
Flur“ mit n = 4 (30 Felder, 43 Lagen, 15 Felder je Farbe, trotzdem keine Pflasterung)."""

import json
import sys
from itertools import combinations
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import vsb_constants as C  # noqa: E402
from vsb_board import corridor_boards, mutilated  # noqa: E402


@pytest.fixture
def hand():
    return mutilated(4)


@pytest.fixture
def corridor4():
    return corridor_boards(4)


@pytest.fixture(scope="session")
def tables():
    return json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def readme():
    return (ROOT / "README.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------------------------------- unabhängige Referenzen

def board_cells(rows, cols, removed=()):
    """Felder spaltenweise, ohne vsb_board."""
    gone = set(removed)
    return [(r, c) for c in range(cols) for r in range(rows) if (r, c) not in gone]


def adjacency(cells):
    """Je Feld die Nachbarfelder, ohne vsb_board."""
    present = set(cells)
    return {(r, c): [d for d in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if d in present] for r, c in cells}


def tilings_by_enumeration(problem):
    """Alle exakten Überdeckungen durch Prüfen ALLER Teilmengen der passenden Größe (nur kleine Aufgaben). Gleich große
    Optionen: bei Dominos muss die Auswahl genau n_items / 2 Steine haben."""
    sizes = {len(o) for o in problem.options}
    if problem.n_items == 0:
        return [()]
    if len(sizes) != 1:
        return []
    size = sizes.pop()
    if problem.n_items % size:
        return []
    out = []
    for selection in combinations(range(problem.n_options), problem.n_items // size):
        used = [i for o in selection for i in problem.options[o]]
        if len(used) == len(set(used)):
            out.append(selection)
    return out


def set_search(cells, rule="smallest"):
    """Algorithmus X auf Python-Mengen, direkt auf den Feldern, ohne den Kern: (Knoten, Lösungen)."""
    near = adjacency(cells)
    order = {cell: i for i, cell in enumerate(cells)}
    # Lagen in derselben Folge wie im Aufgabenbauer: je Feld erst nach unten, dann nach rechts
    moves = [(a, b) for a in cells for b in ((a[0] + 1, a[1]), (a[0], a[1] + 1)) if b in near]
    counts = [0, 0]

    def visit(free):
        if not free:
            counts[1] += 1
            return
        if rule == "first":
            cell = min(free, key=order.__getitem__)
        else:
            cell = min(free, key=lambda x: (sum(1 for d in near[x] if d in free), order[x]))
        for a, b in moves:
            if cell in (a, b) and a in free and b in free:
                counts[0] += 1
                visit(free - {a, b})

    visit(frozenset(cells))
    return counts[0], counts[1]
