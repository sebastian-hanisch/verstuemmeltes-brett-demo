"""Jede Zahl des README. Jeder Test rechnet die Werte nach (oder liest sie aus den eingefrorenen Messreihen, die
`tools/vsb_make_tables.py --check` vollständig neu rechnet) und prüft, dass die README sie in genau dieser Form nennt.

Live gerechnet wird, was in Sekunden geht; die übrigen Werte kommen aus `vsb_messreihen.json`, dazu Stichproben."""

import re

import pytest

import vsb_constants as C
import vsb_runs as R
from vsb_board import corridor_boards, graph_problem, mixed_corners, mutilated
from vsb_core import solve
from vsb_evaluation import fmt_int, median_value, saving_percent
from vsb_lp import lp_status
from vsb_search import memo_count


def cell_row(readme, *cells):
    """Es gibt eine Tabellenzeile, deren erste Zellen genau diese sind."""
    wanted = [str(c) for c in cells]
    for line in readme.splitlines():
        if line.startswith("|"):
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if parts[:len(wanted)] == wanted:
                return True
    return False


def says(readme, *texts):
    flat = re.sub(r"\*\*", "", readme)
    for text in texts:
        assert text in flat, text


def spread(summary):
    return f"{fmt_int(summary['median'])} ({fmt_int(summary['low'])} bis {fmt_int(summary['high'])})"


# ------------------------------------------------------------------------------------------------------- Brettreihe

@pytest.mark.parametrize("n", [4, 6, 8, 10, 12])
def test_brettreihe_zeile(n, tables, readme):
    memo = R.memo_row(mutilated(n))
    assert memo == tables["merken"][str(n)]
    certificate = R.certificate_values(mutilated(n))
    assert not certificate["lp_feasible"]
    if n in C.SEARCH_LIVE:
        plain = R.plain_row(n)
        assert plain["nodes"] == tables["suche"][str(n)]["nodes"]
        plain_text = fmt_int(plain["nodes"])
    elif n == 8:
        plain_text = fmt_int(tables["suche"]["8"]["nodes"])
    elif n == 10:
        assert tables["suche"]["10"]["aborted"] and tables["suche"]["10"]["nodes"] == 20_000_000
        plain_text = "über 20 000 000 (Abbruch)"
    else:
        plain_text = "nicht gerechnet"
    if n in C.CDCL_LIVE:
        cdcl = R.cdcl_row(mutilated(n))
        assert cdcl == tables["cdcl"][str(n)] and cdcl["unsat"] == 5
    cdcl_text = spread(tables["cdcl"][str(n)]) if str(n) in tables["cdcl"] else "nicht gerechnet"
    colours = f"{certificate['colors'][0]} / {certificate['colors'][1]}"
    assert cell_row(readme, n, colours, plain_text, f"{fmt_int(memo['nodes'])} / {fmt_int(memo['states'])}", cdcl_text,
                    "unzulässig")


def test_brettreihe_14_und_wachstum_beim_merken(tables, readme):
    memo = tables["merken"]
    assert (memo["14"]["nodes"], memo["14"]["states"]) == (318_114, 228_790)
    assert all(row["dead"] == row["states"] for row in memo.values())
    assert not lp_status(mutilated(14).problem).feasible
    assert cell_row(readme, 14, "96 / 98", "nicht gerechnet", "318 114 / 228 790", "nicht gerechnet", "unzulässig")
    factors = [memo[str(n + 2)]["nodes"] / memo[str(n)]["nodes"] for n in (6, 8, 10, 12)]
    assert [f"{f:.1f}".replace(".", ",") for f in factors] == ["8,8", "6,7", "5,9", "5,4"]
    says(readme, "um das 8,8-, 6,7-, 5,9- und 5,4-Fache", "höchstens 48 Steine", "5 Löser-Seeds (0 bis 4)",
         "bis zur größten gemessenen Brettgröße (14×14)")
    assert tables["suche"]["10"]["depth"] == 48


def test_kurzfassung(tables, readme):
    row = tables["merken"]["8"]
    nodes = [r["nodes"] for r in tables["nummern"]["8"]]
    says(readme, "959 561 Steine", f"{fmt_int(min(nodes))} bis {fmt_int(max(nodes))}", "30 Felder der einen, 32 der anderen",
         f"{fmt_int(row['nodes'])} Knoten bei {fmt_int(row['states'])} gemerkten Zuständen")


# ------------------------------------------------------------------------------------------- Nummerierung und Item-Wahl

@pytest.mark.parametrize("n,seeds", [(4, range(100)), (6, range(0, 100, 11)), (8, (3,))])
def test_nummerierungen_stichproben_live(n, seeds, tables):
    for seed in seeds:
        live = R.numbering_row(n, seed, with_board=n == 8)
        assert live == tables["nummern"][str(n)][seed]


def test_nummerierungen_tabelle(tables, readme):
    for n in (4, 6, 8):
        rows = tables["nummern"][str(n)]
        nodes = [r["nodes"] for r in rows]
        column = tables["suche"][str(n)]["nodes"]
        below, above = sum(v < column for v in nodes), sum(v > column for v in nodes)
        sides = "alle gleich" if below == above == 0 else f"{below} / {above}"
        assert len(rows) == 100 and not any(r["aborted"] or r["solutions"] for r in rows)
        assert cell_row(readme, f"{n}×{n}", fmt_int(column),
                        f"{fmt_int(min(nodes))} / {fmt_int(median_value(nodes))} / {fmt_int(max(nodes))}", sides)
    says(readme, "alle 100 zufälligen darunter", "beim 6×6 liegen 7 darüber", "Zufalls-Seeds 0 bis 99")


def test_zufaelliges_offenes_feld(tables, readme):
    rows = tables["zufallswahl"]
    nodes = [r["nodes"] for r in rows]
    assert len(rows) == 20 and not any(r["aborted"] for r in rows)
    for seed in (0, 7, 19):
        assert R.random_item_row(seed) == rows[seed]
    base = tables["suche"]["6"]["nodes"]
    assert (round(min(nodes) / base), round(max(nodes) / base)) == (87, 125)
    says(readme, f"{fmt_int(min(nodes))} bis {fmt_int(max(nodes))} Knoten, Median {fmt_int(median_value(nodes))}",
         "87- bis 125-Fache", "20 Zufalls-Seeds 0 bis 19")


def test_erster_abstieg_und_tiefe(tables, readme):
    for n, (depth, state) in {4: (6, 7), 6: (16, 17), 8: (30, 31)}.items():
        column = tables["suche"][str(n)]
        assert (column["depth"], column["state"], column["depth"]) == (depth, state, n * n // 2 - 2)
        assert column["state"] == column["depth"] + 1     # erster Abstieg ohne Rücknahme
    for n in C.SEARCH_LIVE:
        live = R.search_values(mutilated(n))
        assert (live["depth"], live["state"]) == (tables["suche"][str(n)]["depth"], tables["suche"][str(n)]["state"])
    eight = tables["nummern"]["8"]
    first_dive = sum(r["state"] == r["depth"] + 1 for r in eight)
    assert first_dive == 25 and max(r["state"] for r in eight) == 15_738 and {r["depth"] for r in eight} == {30}
    assert sum(r["depth"] == 5 for r in tables["nummern"]["4"]) == 36
    assert sum(r["depth"] == 15 for r in tables["nummern"]["6"]) == 2
    says(readme, "4×4: 6, 6×6: 16, 8×8: 30", "Zustände 7, 17, 31", "in 25 von 100 Fällen", "im Zustand 15 738",
         "36 von 100 Nummerierungen nur 5 Steine", "zwei von 100 nur 15")


def test_dreissig_steine_und_knuth(tables, readme):
    assert tables["suche"]["8"]["states_at_depth"] == 13_922
    others = [r["states_at_depth"] for r in tables["nummern"]["8"]]
    assert (min(others), max(others)) == (568, 51_774)
    says(readme, "13 922 Zuständen", "568 bis 51 774")


def test_kleinster_suchbaum(tables, readme):
    for rows, cols in C.MIN_TREE_BOARDS:
        live = R.min_tree_row(rows, cols)
        assert live == next(r for r in tables["baum"]["min"] if (r["rows"], r["cols"]) == (rows, cols))
        assert cell_row(readme, f"{rows}×{cols}", fmt_int(live["search"]), fmt_int(live["min"]),
                        f"{live['memo_nodes']} / {live['memo_states']}")
    says(readme, "5×6: 234 gegen 35", "aus 234 gegen 35 Knoten am 5×6")


def test_breite_vier(tables, readme):
    narrow = [R.narrow_row(r, c) for r, c in C.NARROW_BOARDS]
    assert narrow == tables["baum"]["schmal"]
    search = [tables["baum"]["min"][1]["search"]] + [r["search"] for r in narrow]
    memo = [tables["baum"]["min"][1]["memo_nodes"]] + [r["memo_nodes"] for r in narrow]
    assert search == [61, 284, 1263, 5561] and memo == [34, 56, 78, 100]
    factors = [b / a for a, b in zip(search, search[1:])]
    assert 4.4 <= min(factors) < max(factors) <= 4.7
    says(readme, "61, 284, 1 263 und 5 561 Knoten", "etwa das 4,4- bis 4,7-Fache", "mit Merken 34, 56, 78 und 100",
         "je 22 mehr")


# ------------------------------------------------------------------------------------------------------ Hall-Menge

def test_hall_mengen(readme):
    sizes = []
    for n in (4, 6, 8, 10, 12, 14):
        values = R.certificate_values(mutilated(n))
        hall = values["hall"]
        assert hall["valid"] and hall["total"] == 1 and hall["worst"] == 0 and values["color_total"] == 2
        sizes.append((len(hall["s"]), len(hall["n"])))
    assert sizes == [(7, 6), (17, 16), (31, 30), (49, 48), (71, 70), (97, 96)]
    says(readme, "7 gegen 6, 17 gegen 16, 31 gegen 30", "49/48, 71/70, 97/96", "auf allen sechs Brettern „unzulässig“")


# ------------------------------------------------------------------------------------------------ Zwei Bretter mit Flur

@pytest.mark.parametrize("n", [4, 6, 8])
def test_flur_zeile(n, tables, readme):
    frozen = tables["flur"][str(n)]
    if n < 8:
        assert R.corridor_row(n) == frozen
    else:
        # die Suche und die feste Folge am n = 8 dauern länger: nur mit --check; Zertifikat, Merken und CDCL live
        puzzle = corridor_boards(n)
        assert R.certificate_values(puzzle) == frozen["certificate"]
        assert R.memo_row(puzzle) == frozen["memo"] and R.memo_row(puzzle, "first") == frozen["memo_first"]
        assert R.cdcl_row(puzzle) == frozen["cdcl"]
    cert = frozen["certificate"]
    first = ("über 3 000 000 (Abbruch)" if frozen["first"]["aborted"] else fmt_int(frozen["first"]["nodes"]))
    assert cell_row(readme, n, f"{cert['cells']} / {cert['options']}", f"{cert['colors'][0]} / {cert['colors'][1]}",
                    f"{cert['matching']} von {cert['cells'] // 2}", f"{len(cert['hall']['s'])} / {len(cert['hall']['n'])}",
                    "unzulässig", fmt_int(frozen["search"]), first,
                    f"{fmt_int(frozen['memo']['nodes'])} / {fmt_int(frozen['memo']['states'])}", spread(frozen["cdcl"]))
    assert not cert["lp_feasible"] and cert["colors"][0] == cert["colors"][1]


def test_flur_kontrolle_und_ohne_flur(tables, readme):
    for n in (4, 6, 8):
        assert R.solvable_row(corridor_boards(n, balanced_each=True)) == tables["flur"]["kontrolle"][str(n)]
    rows = tables["flur"]["kontrolle"]
    assert [rows[n]["first_solution_smallest"] for n in "468"] == [15, 35, 63]
    assert [rows[n]["first_solution_first"] for n in "468"] == [15, 35, 63]
    assert [rows[n]["cells"] // 2 for n in "468"] == [15, 35, 63]
    assert [rows[n]["memo"]["solutions"] for n in "468"] == [144, 2_637_376, 5_935_577_180_416]
    for n in (4, 6):
        assert R.split_corridor_row(n) == tables["flur"]["ohne_flur"][str(n)]
        assert tables["flur"]["ohne_flur"][str(n)]["search"] == solve(mutilated(n).problem).nodes
    says(readme, "nach 15, 35 und 63 Knoten", "144, 2 637 376 und 5 935 577 180 416", "10 (n = 4) und 944 (n = 6)")


# ------------------------------------------------------------------------------------------------------ Zufallslöcher

def test_loecher_reihen(tables, readme):
    live = R.hole_table()
    assert live == tables["loecher"]
    for row in live:
        rest = "keine" if row["rest_median"] is None else f"{row['rest_median']} / {row['rest_max']}"
        assert cell_row(readme, f"{row['n']}, {row['k']}", row["unsolvable"], row["unsolvable_isolated"], rest,
                        f"{row['solvable_median']} / {row['solvable_max']}")
        assert row["aborted"] == 0 and row["count"] == 500 and row["seed"] == 2610 + row["n"] + row["k"]
    last = live[-1]
    assert (last["unsolvable"], last["rest_max"]) == (370, 323)
    says(readme, "370 von 500", "höchstens 323 Knoten", "Budget 300 000 Knoten", "Zufalls-Seed 2610 + n + k")


# ------------------------------------------------------------------------------------------------------ lösbare Bretter

def test_verschiedenfarbige_ecken(tables, readme):
    for n in (4, 6, 8, 10):
        live = R.solvable_row(mixed_corners(n))
        frozen = {k: v for k, v in tables["loesbar"][str(n)].items() if k != "all_without_memo"}
        assert live == frozen
    rows = tables["loesbar"]
    assert [rows[n]["first_solution_smallest"] for n in ("4", "6", "8", "10")] == [7, 17, 31, 49]
    assert [rows[n]["first_solution_first"] for n in ("4", "6", "8", "10")] == [7, 17, 31, 49]
    assert [rows[n]["cells"] // 2 for n in ("4", "6", "8", "10")] == [7, 17, 31, 49]
    assert [rows[n]["memo"]["solutions"] for n in ("4", "6", "8", "10")] == [12, 1624, 2_436_304, 39_584_562_336]
    assert [rows[n]["memo"]["nodes"] for n in ("4", "6", "8", "10")] == [26, 240, 1717, 10666]
    assert [R.mixed_all_nodes(n) for n in (4, 6)] == [rows["4"]["all_without_memo"], rows["6"]["all_without_memo"]]
    assert [rows[n]["all_without_memo"] for n in ("4", "6")] == [47, 6445]
    says(readme, "nach 7, 17, 31 und 49 Knoten", "12, 1 624, 2 436 304 und 39 584 562 336", "26, 240, 1 717 und 10 666",
         "47 und 6 445 Knoten")


# ------------------------------------------------------------------------------------------------------ Gebietsprüfung

GEBIET_NAMES = {"v4": "verstümmelt 4×4", "v6": "verstümmelt 6×6", "v8": "verstümmelt 8×8", "f4": "zwei Bretter n = 4",
                "f6": "zwei Bretter n = 6", "m6": "lösbar 6×6, alle 1 624 Lösungen"}


@pytest.mark.parametrize("key", list(C.E5_BOARDS))
def test_gebietspruefung_zeile(key, tables, readme):
    values = tables["gebiet"][key]
    if key not in C.E5_FROZEN:
        assert R.region_values(key) == values

    def cell(mode):
        row = values[mode]
        if row["nodes"] == 0 and row["first_cut"] == []:
            return f"0 am Start ({fmt_int(row['visits'])})"
        return f"{fmt_int(row['nodes'])} ({fmt_int(row['visits'])})"

    assert cell_row(readme, GEBIET_NAMES[key], fmt_int(values["keine"]["nodes"]), cell("paritaet"), cell("farbe"))
    assert len({values[mode]["solutions"] for mode in values}) == 1


def test_gebietspruefung_prozente(tables, readme):
    eight, six = tables["gebiet"]["v8"], tables["gebiet"]["f6"]
    assert f"{saving_percent(eight['keine']['nodes'], eight['paritaet']['nodes']):.1f}" == "1.2"
    assert f"{saving_percent(six['keine']['nodes'], six['farbe']['nodes']):.1f}" == "24.0"
    says(readme, "nur 1,2 % der Knoten", "11 635 162 Felder", "717 von 944 (n = 6, 24,0 % weniger)", "10 von 12 Knoten (n = 4)")
    assert tables["gebiet"]["m6"]["keine"]["solutions"] == 1624


# ------------------------------------------------------------------------------------------------------------ LP-Lücke

GRAPH_NAMES = {"dreieck": "ein Dreieck", "zwei_ohne": "zwei Dreiecke ohne Brücke",
               "zwei_mit": "zwei Dreiecke mit Brücke", "drei_mitte": "drei Dreiecke an einer Mitte"}
GRAPH_LP = {"dreieck": "zulässig (alle 1/2)", "zwei_ohne": "zulässig (alle 1/2)", "zwei_mit": "zulässig",
            "drei_mitte": "zulässig (z. B. Mitte je 1/3, im Dreieck 1/3, 1/3, 2/3)"}


@pytest.mark.parametrize("key", list(C.GRAPHS))
def test_graph_zeile(key, readme):
    graph = C.GRAPHS[key]
    problem = graph_problem(graph["vertices"], graph["edges"])
    result = solve(problem)
    assert lp_status(problem).feasible
    assert cell_row(readme, GRAPH_NAMES[key], graph["vertices"], result.solutions, GRAPH_LP[key], result.nodes)


@pytest.mark.parametrize("key", list(C.GRAPHS))
def test_die_handloesung_der_lp_stimmt(key):
    """Rein ganzzahlig: an jeder Ecke ist die Summe der Anteile genau 1."""
    graph = C.GRAPHS[key]
    sums = [0] * graph["vertices"]
    for (a, b), numerator in zip(graph["edges"], graph["hand"]):
        assert numerator >= 0
        sums[a] += numerator
        sums[b] += numerator
    assert sums == [graph["denominator"]] * graph["vertices"]


def test_zusammenhaengende_graphen_zahlen(readme):
    says(readme, "(38 bzw. 26 704 beschriftete Graphen)", "Graphen mit 8 Ecken sind nicht aufgezählt")


# ------------------------------------------------------------------------------------------------------------ Texte

def test_literaturteil_ohne_aussage_ueber_jede_item_wahl(readme):
    says(readme, "Für Resolution, die Grundlage heutiger SAT-Löser ohne stärkere Schlussweisen, ist ein exponentieller "
         "Aufwand bewiesen (2^Ω(n), Dantchev und Riis)", "Eine Aussage über jede Item-Wahl von Algorithmus X wird hier "
         "nicht getroffen", "Satz 2.1")
    assert "Junttila" not in readme


def test_frueherer_stand_wird_als_frueher_genannt(readme):
    says(readme, "156 961 bis 599 641", "2, 66, 729 und 10 362", "3, 57 und 741", "4, 45, 774 und 6 462", "3, 46 und 698")


def test_testzahl_der_readme_stimmt_mit_der_suite():
    """Die Zahl im README prüft `readme_test_counts.py`; hier nur, dass genau eine Gesamtzahl dasteht."""
    import conftest

    text = (conftest.ROOT / "README.md").read_text(encoding="utf-8")
    assert len(re.findall(r"^\d+ Tests, Laufzeit", text, re.MULTILINE)) == 1


def test_anzeigetexte_ohne_planungswoerter():
    import conftest

    forbidden = re.compile(r"\b(Stück \d|Linie|Phase 0|Vormessung|Z[1-5]\b|V\d\b|Plan[- ]\d|Saatwert|Spaltenwahl)\b")
    for path in [conftest.ROOT / "README.md", *conftest.ROOT.glob("*.py")]:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "Mehr zur Reihe" in line:
                continue
            assert not forbidden.search(line), f"{path.name}:{number}: {line.strip()}"


def test_memo_ist_wirklich_gleich_der_suche_beim_zaehlen():
    puzzle = mixed_corners(6)
    assert memo_count(puzzle.problem).solutions == solve(puzzle.problem).solutions


def test_959561_steht_nie_ohne_die_nummerierung(readme):
    """Jeder Absatz bzw. jede Tabelle (durch Leerzeilen getrennt), die die Zahl nennt, nennt auch die Nummerierung."""
    blocks = [b for b in readme.split("\n\n") if "959 561" in b]
    assert blocks and all("spaltenweise" in b for b in blocks), [b[:80] for b in blocks if "spaltenweise" not in b]
