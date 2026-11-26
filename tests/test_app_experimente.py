"""Alle Auswahlwerte aller Experimente, die Ränder der Regler, PDF und die Verdikte in der laufenden App."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import vsb_constants as C

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = 300


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=TIMEOUT)
    at.run()
    _ok(at)
    return at


def _ok(at):
    assert not at.exception, [str(e.value) for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def _texts(at):
    return " ".join(e.value for kind in ("success", "info", "warning") for e in getattr(at, kind))


def _metrics(at):
    out = {}
    for m in at.metric:
        out.setdefault(m.label, m.value)      # gleiche Beschriftungen: die erste (oberste) zählt
    return out


def test_start_zeigt_die_kernzahlen():
    at = _app()
    metrics = _metrics(at)
    assert metrics["Suche, spaltenweise: Knoten"] == "959 561" and metrics["mit Merken: Knoten"] == "1 494"
    assert metrics["Felder je Farbe"] == "30 / 32" and metrics["LP-Relaxation"] == "unzulässig"
    assert "959 561 Steine" in _texts(at)


@pytest.mark.parametrize("n", C.E1_SIZES)
@pytest.mark.parametrize("numbering", list(C.E1_NUMBERINGS))
def test_experiment_1_alle_bretter_und_nummerierungen_am_rand_der_schritte(n, numbering):
    at = _app()
    at.radio(key="e1_n").set_value(n).run()
    at.radio(key="e1_num").set_value(numbering).run()
    for seed in (0, 99):
        at.number_input(key="e1_seed").set_value(seed).run()
        slider = at.slider(key="e1_step")
        for value in (int(slider.min), int(slider.max)):
            at.slider(key="e1_step").set_value(value).run()
            _ok(at)


def test_experiment_1_zufallsbutton_und_meldung():
    at = _app()
    at.button(key="e1_seed_button").click().run()
    _ok(at)
    at.radio(key="e1_num").set_value("zufall").run()
    assert "zufällig nummeriert" in _texts(at)


def test_experiment_2_alle_groessen():
    at = _app()
    for n in C.E2_SIZES:
        at.radio(key="e2_n").set_value(n).run()
        _ok(at)
        value = _metrics(at)["CDCL: Konflikte (Median)"]
        assert (value == "nicht gerechnet") == (n >= 12)
    at.radio(key="e2_n").set_value(10).run()
    assert _metrics(at)["ohne Merken: Knoten"] == "> 20 000 000"


@pytest.mark.parametrize("key", list(C.E3_BOARDS))
def test_experiment_3_jedes_brett_mit_und_ohne_menge(key):
    at = _app()
    at.selectbox(key="e3").set_value(key).run()
    _ok(at)
    at.toggle(key="e3_show").set_value(False).run()
    _ok(at)


def test_experiment_3_loesbar_und_unloesbar_im_text():
    at = _app()
    at.selectbox(key="e3").set_value("m8").run()
    assert "Lösbar:" in _texts(at)
    at.selectbox(key="e3").set_value("f6").run()
    assert "Farbargument sagt nichts" in _texts(at)


@pytest.mark.parametrize("n", C.E4_SIZES)
def test_experiment_4_raender(n):
    at = _app()
    at.radio(key="e4_n").set_value(n).run()
    for k in (C.E4_K_MIN, C.E4_K_MAX):
        at.slider(key="e4_k").set_value(k).run()
        _ok(at)
    at.select_slider(key="e4_count").set_value(C.E4_COUNTS[0]).run()
    at.number_input(key="e4_seed").set_value(C.SEED_MAX).run()
    _ok(at)
    at.button(key="e4_seed_button").click().run()
    _ok(at)


def test_experiment_4_k_gleich_eins_meldet_keine_wirkung():
    at = _app()
    at.slider(key="e4_k").set_value(1).run()
    assert "nichts Unlösbares" in _texts(at)


@pytest.mark.parametrize("board", list(C.E5_BOARDS))
def test_experiment_5_jedes_brett_und_jede_pruefung(board):
    at = _app()
    at.selectbox(key="e5").set_value(board).run()
    for mode in C.E5_MODES:
        at.radio(key="e5_mode").set_value(mode).run()
        _ok(at)


@pytest.mark.parametrize("graph", list(C.GRAPHS))
def test_experiment_6_jeder_graph(graph):
    at = _app()
    at.radio(key="e6").set_value(graph).run()
    _ok(at)


EXPECTED = {
    "8×8 verstümmelt": ("8×8, spaltenweise nummeriert: 959 561 gesetzte Steine", "schon am Start",
                       "LP zulässig, aber keine Überdeckung"),
    "4×4 von Hand": ("4×4, spaltenweise nummeriert: 10 gesetzte Steine", "schon am Start",
                     "LP zulässig, aber keine Überdeckung"),
    "Zwei Bretter mit Flur": ("Farbargument sagt nichts", "Der Start ist farblich ausgeglichen", "717 von 944"),
    "Lösbar: Ecken verschiedener Farbe": ("Lösbar:", "Keine Prüfung schneidet etwas ab", "1 624"),
    "Zufällige Löcher": ("53 von 500 Brettern unlösbar", "höchstens 724", "nicht gleich schwer"),
    "Drei Dreiecke an einer Mitte": ("LP zulässig, aber keine Überdeckung", "5 Knoten", "4×4, spaltenweise"),
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_zeigt_die_erwarteten_verdikte(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    _ok(at)
    text = _texts(at).replace("**", "")
    for part in EXPECTED[name]:
        assert part in text, (name, part)


def test_pdf_wird_erst_auf_klick_erzeugt():
    at = _app()
    assert not at.get("download_button")
    at.button(key="pdf_button").click().run()
    _ok(at)
    assert at.get("download_button")


def test_pdf_inhalt():
    from vsb_pdf_export import build_pdf, latin1

    data = build_pdf("Titel – Test", "8x8", "**Fett** „Zitat“ yᵀ1 ≤ 0", [("a", "1")], "Hinweis")
    assert data[:4] == b"%PDF" and len(data) > 600
    assert latin1("„a“ – ≤ yᵀ −") == '"a" - <= y^T -'


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_959561_steht_in_der_app_nie_ohne_die_nummerierung(name):
    """Verdikte, Absätze und Bildunterschriften, die die Zahl nennen, nennen auch die Nummerierung."""
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    for kind in ("success", "info", "warning", "markdown", "caption"):
        for element in getattr(at, kind):
            if "959 561" in element.value:
                assert "spaltenweise" in element.value.lower(), (kind, element.value[:200])
