"""Konstanten: Bretter der Experimente, Reglergrenzen, Messeinstellungen, Farben und Presets."""

from pathlib import Path

TABLES_PATH = Path(__file__).resolve().parent / "vsb_messreihen.json"
SEED_MAX = 999999

# -------------------------------------------------------------------------------------------- Messeinstellungen (Tabellen)
NUMBERING_SEEDS = tuple(range(100))        # zufällige Item-Nummerierungen, Experiment 1
RANDOM_ITEM_SEEDS = tuple(range(20))       # zufälliges offenes Item statt kürzester Liste, 6×6
RANDOM_ITEM_BUDGET = 300_000
CDCL_SEEDS = tuple(range(5))               # Löser-Seeds
SEARCH_LIVE = (4, 6)                       # vollständige Suche ohne Gedächtnis wird live gerechnet
SEARCH_BUDGET_10 = 20_000_000              # 10×10: Abbruch nach so vielen Knoten (vorgerechnet)
MEMO_LIVE = (4, 6, 8, 10, 12)              # mit Gedächtnis live; 14 vorgerechnet
CDCL_LIVE = (4, 6, 8)                      # CDCL live; 10 vorgerechnet, 12 und 14 nicht gerechnet
CDCL_FROZEN = (10,)
FIRST_RULE_BUDGET = 3_000_000              # feste Item-Folge am Flur-Brett
HOLE_BUDGET = 300_000                      # Knotenbudget je zufällig durchlöchertem Brett
HOLE_ROWS = ((6, 2), (6, 4), (8, 2), (8, 4), (8, 8))
HOLE_ROW_COUNT = 500


def hole_row_seed(n: int, k: int) -> int:
    """Zufalls-Seed einer Zeile der Löcher-Tabelle."""
    return 2610 + n + k


MIN_TREE_BOARDS = ((4, 4), (4, 6), (5, 6))         # kleinstmöglicher Suchbaum (vorgerechnet)
NARROW_BOARDS = ((4, 8), (4, 10), (4, 12))         # nur Standardregel und Gedächtnis

# ------------------------------------------------------------------------------------------------------------ Experimente
E1_SIZES = (4, 6, 8)
E1_NUMBERINGS = {"spalten": "spaltenweise", "zufall": "zufällig"}
E1_STEP_MAX = 31                           # Schritte bis zur tiefsten Teilpflasterung: 8×8 hat 30 Steine, dazu das leere Brett
E2_SIZES = (4, 6, 8, 10, 12, 14)

# Bretter in Experiment 3: Schlüssel -> (Art, n)
E3_BOARDS = {
    "v4": "Verstümmelt 4×4", "v6": "Verstümmelt 6×6", "v8": "Verstümmelt 8×8", "v10": "Verstümmelt 10×10",
    "v14": "Verstümmelt 14×14", "f4": "Zwei Bretter mit Flur, n = 4", "f6": "Zwei Bretter mit Flur, n = 6",
    "f8": "Zwei Bretter mit Flur, n = 8", "k6": "Zwei Bretter mit Flur, lösbare Kontrolle, n = 6",
    "m8": "Lösbar: 8×8, Ecken verschiedener Farbe fehlen",
    "z84": "Zufällige Löcher 8×8: erstes unlösbares ohne Feld ohne Nachbarn",
    "z84i": "Zufällige Löcher 8×8: erstes unlösbares mit Feld ohne Nachbarn",
}
E3_HOLE_PICKS = {"z84": False, "z84i": True}       # Schlüssel -> „mit Feld ohne Nachbarn“?
E3_HOLE_SETTING = (8, 4)                           # n, k; Zufalls-Seed hole_row_seed(8, 4)

E4_SIZES = (6, 8)
E4_K_MIN, E4_K_MAX = 1, 8
E4_COUNTS = (100, 200, 300, 400, 500)

E5_BOARDS = {"v4": "Verstümmelt 4×4", "v6": "Verstümmelt 6×6", "v8": "Verstümmelt 8×8",
             "f4": "Zwei Bretter mit Flur, n = 4", "f6": "Zwei Bretter mit Flur, n = 6",
             "m6": "Lösbar 6×6 (alle Lösungen)"}
E5_FROZEN = ("v8",)                                # Parität am 8×8 dauert einige Sekunden
E5_MODES = {"keine": "ohne Prüfung", "paritaet": "Parität", "farbe": "Farbe je Gebiet"}

# Graphen in Experiment 6: Ecken, Kanten, Lage der Ecken fürs Bild, eine Lösung der LP von Hand (als Zähler über 3)
_TRI_A = ((0, 1), (1, 2), (0, 2))
GRAPHS = {
    "dreieck": {
        "label": "Ein Dreieck", "vertices": 3, "edges": _TRI_A,
        "pos": ((0.0, 0.0), (1.0, 0.0), (0.5, 0.9)), "hand": (3, 3, 3), "denominator": 6,
    },
    "zwei_ohne": {
        "label": "Zwei Dreiecke ohne Brücke", "vertices": 6, "edges": _TRI_A + ((3, 4), (4, 5), (3, 5)),
        "pos": ((0.0, 0.0), (0.0, 1.0), (0.8, 0.5), (2.2, 0.5), (3.0, 0.0), (3.0, 1.0)),
        "hand": (3, 3, 3, 3, 3, 3), "denominator": 6,
    },
    "zwei_mit": {
        "label": "Zwei Dreiecke mit Brücke", "vertices": 6, "edges": _TRI_A + ((3, 4), (4, 5), (3, 5), (2, 3)),
        "pos": ((0.0, 0.0), (0.0, 1.0), (0.8, 0.5), (2.2, 0.5), (3.0, 0.0), (3.0, 1.0)),
        "hand": (3, 3, 3, 3, 3, 3, 0), "denominator": 6,
    },
    "drei_mitte": {
        "label": "Drei Dreiecke an einer Mitte", "vertices": 10,
        "edges": ((1, 2), (2, 3), (1, 3), (4, 5), (5, 6), (4, 6), (7, 8), (8, 9), (7, 9), (0, 1), (0, 4), (0, 7)),
        "pos": ((0.0, 0.0), (0.0, 1.0), (-0.55, 2.0), (0.55, 2.0), (0.87, -0.5), (2.0, -0.6), (1.45, -1.55),
                (-0.87, -0.5), (-1.45, -1.55), (-2.0, -0.6)),
        "hand": (2, 4, 2, 2, 4, 2, 2, 4, 2, 2, 2, 2), "denominator": 6,
    },
}
# „hand“: Zähler in Sechsteln. Beim Fall „drei Dreiecke an einer Mitte“ bekommen die Kanten zur Mitte je 1/3, in jedem
# Dreieck die beiden Kanten an der angebundenen Ecke je 1/3 und die dritte 2/3.

# ----------------------------------------------------------------------------------------------------------------- Farben
COLOR_LIGHT = "#efe6d2"
COLOR_DARK = "#b9a27c"
COLOR_REMOVED = "rgba(130,130,130,0.12)"
COLOR_S = "#e07b39"
COLOR_N = "#3b73b9"
COLOR_STONE = "rgba(47,107,101,0.88)"
COLOR_STONE_LINE = "#173f3b"
COLOR_FREE = "rgba(214,69,65,0.35)"
COLOR_ITEM = "#d64541"
COLOR_BAR = "#2F6B65"
COLOR_BAR_ALT = "#8d99ae"
COLOR_ACCENT = "#e07b39"
REGION_COLORS = ("rgba(59,115,185,0.55)", "rgba(224,123,57,0.55)", "rgba(112,173,71,0.55)", "rgba(155,89,182,0.55)",
                 "rgba(214,69,65,0.55)", "rgba(241,196,15,0.55)", "rgba(26,188,156,0.55)", "rgba(127,140,141,0.55)")

# ----------------------------------------------------------------------------------------------------------------- Presets
_BASE = {"e1_n": 8, "e1_num": "spalten", "e1_seed": 0, "e1_step": 31, "e2_n": 8, "e3": "v8", "e3_show": True,
         "e4_n": 8, "e4_k": 4, "e4_seed": 2622, "e4_count": 500, "e5": "v8", "e5_mode": "farbe", "e6": "drei_mitte"}


def _preset(**changes):
    return {**_BASE, **changes}


PRESETS = {
    "8×8 verstümmelt": _preset(),
    "4×4 von Hand": _preset(e1_n=4, e1_step=7, e2_n=4, e3="v4", e5="v4", e5_mode="paritaet", e6="dreieck"),
    "Zwei Bretter mit Flur": _preset(e1_n=6, e1_step=17, e2_n=6, e3="f6", e5="f6", e5_mode="farbe"),
    "Lösbar: Ecken verschiedener Farbe": _preset(e1_n=6, e1_step=17, e2_n=6, e3="m8", e5="m6", e5_mode="farbe"),
    "Zufällige Löcher": _preset(e1_n=6, e1_step=17, e2_n=6, e3="z84", e4_n=8, e4_k=4, e4_seed=2622, e4_count=500,
                                e5="v6", e5_mode="paritaet"),
    "Drei Dreiecke an einer Mitte": _preset(e1_n=4, e1_step=7, e2_n=4, e3="v4", e5="v4", e5_mode="farbe",
                                            e6="drei_mitte"),
}
PRESET_HELP = {
    "8×8 verstümmelt": "Das 8×8-Brett ohne zwei gegenüberliegende Ecken: die Suche, Merken, der CDCL-Löser, der Beweis "
                       "in ±1 und die Gebietsprüfung nach Farben.",
    "4×4 von Hand": "Die kleinste Fassung zum Nachrechnen: 4×4 ohne zwei Ecken, 10 Knoten; in Experiment 5 die Parität.",
    "Zwei Bretter mit Flur": "Farblich ausgeglichen und trotzdem unlösbar: das Farbargument sagt nichts, eine kleinere "
                             "Menge S schon.",
    "Lösbar: Ecken verschiedener Farbe": "Zum Vergleich eine lösbare Aufgabe: keine Menge S verletzt die Hall-Bedingung, "
                                         "die Gebietsprüfung schneidet nichts ab.",
    "Zufällige Löcher": "500 Bretter 8×8 mit je 4 Löchern je Farbe: wie schwer sind die unlösbaren darunter?",
    "Drei Dreiecke an einer Mitte": "Ein Graph ohne Farben: die LP ist zulässig, eine Überdeckung gibt es nicht.",
}
