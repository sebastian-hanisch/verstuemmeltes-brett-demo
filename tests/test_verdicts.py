"""Verdikte (reine Funktionen) an handgesetzten Werten: Zweige, Schwellen und jede Zahl im Text."""

import vsb_evaluation as E


def test_zahlformate():
    assert E.fmt_int(1234567) == "1 234 567" and E.fmt_dec(1.25, 2) == "1,25"
    assert E.plural(1, "Feld", "Felder") == "1 Feld" and E.plural(2, "Feld", "Felder") == "2 Felder"
    assert E.median_value([5, 1, 9]) == 5 and E.median_value([1, 2, 5, 10]) == 3


def test_kernfrage_drei_zweige():
    kind, text = E.verdict_core(8, 959561, False, (30, 32), False)
    assert kind == "success" and "959 561" in text and "30" in text and "32" in text and "8×8" in text
    assert "LP ist ebenfalls unzulässig" in text and "spaltenweise" in text
    kind, _ = E.verdict_core(8, 959561, False, (31, 31), True)
    assert kind == "info"
    kind, text = E.verdict_core(10, 5, True, (48, 50), True)
    assert kind == "warning" and "LP ist" not in text


def test_suche_alle_unter_alle_ueber_und_gemischt():
    _, text = E.verdict_search(8, "spalten", 0, 100, 0, False, 100, [10, 20, 30])
    assert "keine Pflasterung" in text and "alle unter den 100" in text and "10 bis 30" in text and "Median 20" in text
    _, text = E.verdict_search(8, "spalten", 0, 100, 0, False, 5, [10, 20, 30])
    assert "alle über den 5" in text
    _, text = E.verdict_search(8, "zufall", 7, 25, 0, False, 20, [10, 25, 30])
    assert "Zufalls-Seed 7" in text and "Spaltenweise nummeriert sind es 20" in text
    assert "gegen die 20 der spaltenweisen: 1-mal darunter, 2-mal darüber" in text
    _, text = E.verdict_search(6, "spalten", 0, 9, 4, False, 9, [9])
    assert "4 Lösungen" in text


def test_kleinster_baum_gleich_und_kleiner():
    rows = [{"rows": 4, "cols": 4, "search": 10, "min": 10}, {"rows": 5, "cols": 6, "search": 234, "min": 35}]
    kind, text = E.verdict_min_tree(rows)
    assert kind == "info" and "4×4" in text and "5×6" in text and "35 statt 234" in text and "nicht gemessen" in text
    _, text = E.verdict_min_tree(rows[:1])
    assert "5×6" not in text
    _, text = E.verdict_min_tree([{"rows": 6, "cols": 6, "search": 944, "min": None}])
    assert "kein kleinster Baum" in text


def test_merken_und_cdcl_texte():
    memo = {"nodes": 1494, "states": 1158, "dead": 1158, "aborted": False}
    cdcl = {"median": 774, "low": 513, "high": 1006, "conflicts": [1, 2, 3, 4, 5]}
    kind, text = E.verdict_memo_cdcl(8, {"nodes": 959561, "aborted": False}, memo, cdcl, [4, 14], [4, 10])
    assert kind == "info"
    for part in ("959 561", "1 494", "1 158", "alle ohne Lösung", "774", "513", "1 006", "5 Löser-Seeds", "14×14", "10×10"):
        assert part in text
    assert "nicht verglichen" in text
    _, text = E.verdict_memo_cdcl(12, None, memo, None, [4, 14], [4, 10])
    assert "nicht gerechnet" in text and "Konflikte** (" not in text
    _, text = E.verdict_memo_cdcl(10, {"nodes": 20000000, "aborted": True}, memo, cdcl, [4, 14], [4, 10])
    assert "bricht die Suche nach 20 000 000 Knoten" in text
    partly = {"nodes": 5, "states": 4, "dead": 2, "aborted": False}
    assert "davon 2 ohne Lösung" in E.verdict_memo_cdcl(4, None, partly, None, [4], [4])[1]
    assert E.verdict_memo_cdcl(4, None, {**memo, "aborted": True}, None, [4], [4])[0] == "warning"
    unclear = {**cdcl, "median": None}
    assert "unentschieden" in E.verdict_memo_cdcl(4, None, memo, unclear, [4], [4])[1]


def _certificate(**changes):
    base = {"cells": 62, "options": 108, "colors": [30, 32], "matching": 30, "solvable": False, "color_total": 2,
            "color_valid": True, "color_worst": 0, "lp_feasible": False, "lp_vertex": None,
            "hall": {"s": [[0, 0]] * 31, "n": [[0, 0]] * 30, "total": 1, "worst": 0, "valid": True}}
    return {**base, **changes}


def test_zertifikat_farbargument_ausgeglichen_einzelfeld_und_loesbar():
    _, text = E.verdict_certificate(_certificate())
    assert "genügt schon das Farbargument" in text and "31 − 30 = 1" in text and "108" in text
    _, text = E.verdict_certificate(_certificate(colors=[31, 31]))
    assert "Farbargument sagt nichts" in text and "31 Feldern" in text and "30 Nachbarfelder" in text
    one = {"s": [[0, 0]], "n": [], "total": 1, "worst": 0, "valid": True}
    _, text = E.verdict_certificate(_certificate(colors=[31, 31], hall=one))
    assert "keinen Nachbarn" in text and "1 − 0 = 1" in text
    kind, text = E.verdict_certificate(_certificate(solvable=True, hall=None, lp_feasible=True, lp_vertex="ganzzahlig"))
    assert kind == "success" and "Lösbar" in text and "ganzzahligen Ecklösung" in text
    assert E.verdict_certificate(_certificate(solvable=True, hall=None, lp_feasible=False))[0] == "error"
    assert E.verdict_certificate(_certificate(lp_feasible=True))[0] == "error"
    assert E.verdict_certificate(_certificate(hall=None))[0] == "error"


def _holes(**changes):
    base = {"count": 500, "unsolvable": 53, "unsolvable_isolated": 28, "rest_median": 3, "rest_max": 724, "aborted": 0}
    return {**base, **changes}


def test_loecher_zweige_und_schwelle():
    kind, text = E.verdict_holes(8, 4, _holes(), 959561)
    assert kind == "success"
    for part in ("53 von 500", "28 davon", "übrigen 25", "Median 3", "724", "959 561", "nicht gleich schwer"):
        assert part in text
    assert E.verdict_holes(8, 4, _holes(rest_max=959561), 959561)[0] == "warning"
    assert E.verdict_holes(8, 4, _holes(rest_max=959560), 959561)[0] == "success"
    kind, text = E.verdict_holes(8, 1, _holes(unsolvable=0, unsolvable_isolated=0), 959561)
    assert kind == "info" and "nichts Unlösbares" in text and "schwer" not in text
    kind, text = E.verdict_holes(8, 2, _holes(unsolvable=4, unsolvable_isolated=4, rest_median=None, rest_max=None), 959561)
    assert kind == "info" and "Andere unlösbare Bretter gibt es in dieser Folge nicht" in text
    kind, text = E.verdict_holes(8, 4, _holes(aborted=2), 959561)
    assert kind == "warning" and "nicht entschieden" in text


def _mode(nodes, cut, visits, solutions=0, first_cut=None, aborted=False):
    return {"nodes": nodes, "cut": cut, "visits": visits, "solutions": solutions, "first_cut": first_cut,
            "aborted": aborted}


def test_gebietspruefung_zweige():
    values = {"keine": _mode(959561, 0, 0), "paritaet": _mode(947708, 5, 11635162), "farbe": _mode(0, 1, 62, first_cut=[])}
    kind, text = E.verdict_region(values)
    assert kind == "success" and "schon am Start" in text and "1,2 %" in text and "11 635 162" in text
    values = {"keine": _mode(944, 0, 0), "paritaet": _mode(941, 137, 39329), "farbe": _mode(717, 137, 30190, first_cut=[1])}
    kind, text = E.verdict_region(values)
    assert kind == "info" and "717 von 944" in text and "24,0 %" in text and "0,3 %" in text
    nothing = {k: _mode(6445, 0, 28268, solutions=1624) for k in ("keine", "paritaet", "farbe")}
    kind, text = E.verdict_region(nothing)
    assert kind == "info" and "Keine Prüfung schneidet etwas ab" in text and "1 624" in text
    broken = {**nothing, "farbe": _mode(1, 0, 0, solutions=1)}
    assert E.verdict_region(broken)[0] == "error"
    half = {**nothing, "farbe": _mode(1, 0, 0, solutions=1624, aborted=True)}
    assert E.verdict_region(half)[0] == "warning"


def test_graph_zweige():
    kind, text = E.verdict_graph(10, 0, True, "halbzahlig", 5)
    assert kind == "warning" and "5 Knoten" in text and "ungerade" not in text
    assert "ungerade" in E.verdict_graph(3, 0, True, "halbzahlig", 2)[1]
    assert E.verdict_graph(4, 0, False, None, 3)[0] == "success"
    kind, text = E.verdict_graph(6, 1, True, "halbzahlig", 4)
    assert kind == "info" and "1 Überdeckung" in text and "halbzahlige Ecklösung" in text and "nicht" in text
    assert "ganzzahlige Ecklösung" in E.verdict_graph(6, 1, True, "ganzzahlig", 4)[1]
    assert E.verdict_graph(6, 1, False, None, 4)[0] == "error"
