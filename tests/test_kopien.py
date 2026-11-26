"""Die kopierten Module stimmen nach dem Modulkopf wörtlich mit ihren Quellen überein (bis auf das Präfix in den Importen).
Übersprungen, wenn die Quell-Demo nicht neben diesem Repo liegt."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PAARE = [
    ("vsb_core.py", "algorithmus-x-demo/axu_core.py", []),
    ("vsb_instanzen.py", "algorithmus-x-demo/axu_instanzen.py", [("from axu_core import", "from vsb_core import")]),
    ("vsb_rng.py", "algorithmus-x-demo/axu_rng.py", []),
    ("vsb_cdcl.py", "konfliktlernen-demo/kfl_cdcl.py", [("from kfl_rng import", "from vsb_rng import")]),
]


def _body(text: str) -> str:
    """Alles nach dem Modul-Docstring (eine Kommentarzeile davor wird mit übersprungen)."""
    text = text.replace("\r\n", "\n")
    doc = ast.parse(text).body[0]
    assert isinstance(doc, ast.Expr)
    return "".join(text.splitlines(keepends=True)[doc.end_lineno:])


@pytest.mark.parametrize("copy,source,replacements", PAARE, ids=[p[0] for p in PAARE])
def test_kopie_stimmt_mit_der_quelle_ueberein_falls_vorhanden(copy, source, replacements):
    path = ROOT.parent / source
    if not path.exists():
        pytest.skip(f"Quelle {source} liegt nicht neben diesem Repo")
    expected = _body(path.read_text(encoding="utf-8"))
    for old, new in replacements:
        assert old in expected
        expected = expected.replace(old, new)
    assert _body((ROOT / copy).read_text(encoding="utf-8")) == expected


def test_jede_kopie_nennt_ihre_herkunft():
    for copy, source, _ in PAARE:
        head = ast.get_docstring(ast.parse((ROOT / copy).read_text(encoding="utf-8")))
        assert source.split("/")[1] in head and source.split("/")[0] in head


def test_der_zufallsgenerator_liefert_die_bekannte_folge():
    from vsb_rng import SplitMix64

    rng = SplitMix64(0)
    assert rng.next_u64() == 0xE220A8397B1DCDAF          # erster Wert der SplitMix64-Referenz zum Startwert 0
    assert 0 <= SplitMix64(1).random() < 1
