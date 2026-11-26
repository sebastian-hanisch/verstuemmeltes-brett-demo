"""Erzeugt die eingefrorenen Messreihen `vsb_messreihen.json` (alles Zählungen, ohne Zeiten, auf jeder Plattform gleich).

    python tools/vsb_make_tables.py                 # alle Teile rechnen und schreiben (zusammen etwa 7 bis 12 Minuten)
    python tools/vsb_make_tables.py --check         # alle Teile neu rechnen und mit der Datei vergleichen
    python tools/vsb_make_tables.py --check --teil flur --teil baum   # nur einzelne Teile

Teile: suche, nummern, zufallswahl, merken, cdcl, flur, loesbar, gebiet, baum, loecher."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import vsb_constants as C  # noqa: E402
import vsb_runs as R  # noqa: E402
from vsb_board import corridor_boards, mixed_corners, mutilated  # noqa: E402


def teil_suche() -> dict:
    """Verstümmeltes Brett, vollständige Suche; 10×10 bricht am Knotenbudget ab."""
    out = {str(n): R.search_values(mutilated(n)) for n in (4, 6, 8)}
    out["10"] = R.search_values(mutilated(10), node_budget=C.SEARCH_BUDGET_10)
    return out


def teil_nummern() -> dict:
    """100 zufällige Item-Nummerierungen je Größe; beim 8×8 mit der tiefsten Teilpflasterung (für die App)."""
    return {str(n): [R.numbering_row(n, seed, with_board=n == 8) for seed in C.NUMBERING_SEEDS] for n in C.E1_SIZES}


def teil_zufallswahl() -> list:
    return [R.random_item_row(seed) for seed in C.RANDOM_ITEM_SEEDS]


def teil_merken() -> dict:
    return {str(n): R.memo_row(mutilated(n)) for n in C.E2_SIZES}


def teil_cdcl() -> dict:
    return {str(n): R.cdcl_row(mutilated(n)) for n in C.CDCL_LIVE + C.CDCL_FROZEN}


def teil_flur() -> dict:
    out = {str(n): R.corridor_row(n) for n in (4, 6, 8)}
    out["kontrolle"] = {str(n): R.solvable_row(corridor_boards(n, balanced_each=True)) for n in (4, 6, 8)}
    out["ohne_flur"] = {str(n): R.split_corridor_row(n) for n in (4, 6)}
    return out


def teil_loesbar() -> dict:
    out = {str(n): R.solvable_row(mixed_corners(n)) for n in (4, 6, 8, 10)}
    for n in (4, 6):
        out[str(n)]["all_without_memo"] = R.mixed_all_nodes(n)
    return out


def teil_gebiet() -> dict:
    return {key: R.region_values(key) for key in C.E5_BOARDS}


def teil_baum() -> dict:
    return {"min": [R.min_tree_row(r, c) for r, c in C.MIN_TREE_BOARDS],
            "schmal": [R.narrow_row(r, c) for r, c in C.NARROW_BOARDS]}


def teil_loecher() -> list:
    return R.hole_table()


TEILE = {"suche": teil_suche, "nummern": teil_nummern, "zufallswahl": teil_zufallswahl, "merken": teil_merken,
         "cdcl": teil_cdcl, "flur": teil_flur, "loesbar": teil_loesbar, "gebiet": teil_gebiet, "baum": teil_baum,
         "loecher": teil_loecher}


def dump(value: dict) -> str:
    """Eine Zeile je Eintrag der zweiten Ebene, damit die Datei lesbar bleibt, ohne riesig zu werden."""
    parts = []
    for name in sorted(value):
        inner = value[name]
        if isinstance(inner, dict):
            body = ",\n".join(f"  {json.dumps(k)}: {json.dumps(inner[k], ensure_ascii=False, separators=(',', ':'))}"
                              for k in inner)
            parts.append(f" {json.dumps(name)}: {{\n{body}\n }}")
        else:
            body = ",\n".join(f"  {json.dumps(item, ensure_ascii=False, separators=(',', ':'))}" for item in inner)
            parts.append(f" {json.dumps(name)}: [\n{body}\n ]")
    return "{\n" + ",\n".join(parts) + "\n}\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Eingefrorene Messreihen erzeugen oder prüfen")
    parser.add_argument("--check", action="store_true", help="neu rechnen und mit der Datei vergleichen, nichts schreiben")
    parser.add_argument("--teil", action="append", choices=list(TEILE), help="nur diese Teile")
    args = parser.parse_args(argv)
    teile = args.teil or list(TEILE)
    stored = json.loads(C.TABLES_PATH.read_text(encoding="utf-8")) if C.TABLES_PATH.exists() else {}
    wrong = []
    for name in teile:
        start = time.time()
        value = json.loads(json.dumps(TEILE[name]()))   # dieselbe Form wie nach dem Lesen aus JSON
        verdict = ""
        if args.check:
            same = stored.get(name) == value
            verdict = "stimmt" if same else "WEICHT AB"
            if not same:
                wrong.append(name)
        else:
            stored[name] = value
            C.TABLES_PATH.write_text(dump(stored), encoding="utf-8", newline="\n")
        print(f"{name:12s} {time.time() - start:7.1f} s  {verdict}", flush=True)
    if args.check:
        print(f"GESAMT: {len(teile)} Teile geprüft, {len(wrong)} Abweichungen" + (f": {', '.join(wrong)}" if wrong else ""))
    else:
        print(f"geschrieben: {C.TABLES_PATH.name} ({C.TABLES_PATH.stat().st_size} Bytes)")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
