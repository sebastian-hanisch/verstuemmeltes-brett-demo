"""Plotly-Abbildungen und Tabellen der Anzeige. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen
nicht am Diagramm hängen bleiben. Alle Bretter werden gleich gezeichnet."""

from __future__ import annotations

from fractions import Fraction

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import vsb_constants as C
from vsb_board import color
from vsb_evaluation import fmt_int

BIN_EDGES = ((0, 0, "0"), (1, 2, "1–2"), (3, 5, "3–5"), (6, 10, "6–10"), (11, 20, "11–20"), (21, 50, "21–50"),
             (51, 100, "51–100"), (101, 500, "101–500"), (501, None, "über 500"))


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height, legend=False):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)",
                      showlegend=legend, legend=dict(orientation="h", y=-0.2))
    return lock_axes(fig)


# ----------------------------------------------------------------------------------------------------------------- Bretter

def board_height(rows: int) -> int:
    return min(460, 36 * rows + 30)


def build_board(puzzle, stones=(), s_cells=(), n_cells=(), item=None, regions=None, height=None):
    """Das Brett: helle und dunkle Felder (die beiden Farben), fehlende Felder grau mit ×. `stones`: gesetzte Optionen als
    Dominosteine; `s_cells` (+1) und `n_cells` (−1) für das Zertifikat; `item`: das gewählte Feld; `regions`: freie Gebiete
    mit Farbzahlen."""
    rows, cols = puzzle.rows, puzzle.cols
    present = set(puzzle.cells)
    shapes, annotations = [], []

    def rect(r0, c0, r1, c1, fill, line="rgba(90,90,90,0.55)", width=1, inset=0.0, layer="below"):
        shapes.append(dict(type="rect", x0=c0 + inset, x1=c1 + 1 - inset, y0=r0 + inset, y1=r1 + 1 - inset,
                           fillcolor=fill, line=dict(color=line, width=width), layer=layer))

    def text(r, c, label, size=12, colour="#111"):
        annotations.append(dict(x=c + 0.5, y=r + 0.5, text=label, showarrow=False, font=dict(size=size, color=colour)))

    for r in range(rows):
        for c in range(cols):
            if (r, c) in present:
                rect(r, c, r, c, C.COLOR_DARK if color((r, c)) == 0 else C.COLOR_LIGHT)
            else:
                rect(r, c, r, c, C.COLOR_REMOVED, line="rgba(128,128,128,0.35)")
                text(r, c, "×", 12, "rgba(128,128,128,0.9)")
    if regions is not None:
        for k, region in enumerate(regions):
            fill = C.REGION_COLORS[k % len(C.REGION_COLORS)]
            for r, c in region["cells"]:
                rect(r, c, r, c, fill, line="rgba(0,0,0,0)", layer="above")
            r, c = region["cells"][len(region["cells"]) // 2]
            text(r, c, f"{region['colors'][0]}:{region['colors'][1]}", 12)
    for r, c in s_cells:
        rect(r, c, r, c, C.COLOR_S, inset=0.1, layer="above")
        text(r, c, "+1", 12, "#111")
    for r, c in n_cells:
        rect(r, c, r, c, C.COLOR_N, inset=0.1, layer="above")
        text(r, c, "−1", 12, "#fff")
    for option in stones:
        (r0, c0), (r1, c1) = sorted(puzzle.cells[i] for i in puzzle.problem.options[option])
        rect(r0, c0, r1, c1, C.COLOR_STONE, line=C.COLOR_STONE_LINE, width=1.5, inset=0.12, layer="above")
    if item is not None:
        r, c = puzzle.cells[item]
        rect(r, c, r, c, "rgba(0,0,0,0)", line=C.COLOR_ITEM, width=3, inset=0.04, layer="above")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, cols], y=[0, rows], mode="markers", marker=dict(opacity=0), hoverinfo="skip"))
    fig.update_layout(shapes=shapes, annotations=annotations)
    fig.update_xaxes(visible=False, constrain="domain")
    fig.update_yaxes(visible=False, autorange="reversed", scaleanchor="x", constrain="domain")
    _base(fig, height or board_height(rows))
    fig.update_layout(margin=dict(l=4, r=4, t=4, b=4))
    return fig


# ------------------------------------------------------------------------------------------------------------- Experiment 1

def build_numbering_distribution(values, column_value: int, current: int | None):
    """Histogramm der Knotenzahlen über die zufälligen Nummerierungen; gestrichelt spaltenweise, orange die gewählte."""
    fig = go.Figure(go.Histogram(x=list(values), nbinsx=20, marker_color=C.COLOR_BAR, name="zufällige Nummerierungen",
                                 hovertemplate="%{x} Knoten: %{y} Nummerierungen<extra></extra>"))
    fig.add_vline(x=column_value, line_dash="dash", line_color="#555",
                  annotation_text="spaltenweise", annotation_position="top left")
    if current is not None:
        fig.add_vline(x=current, line_color=C.COLOR_ACCENT, line_width=3)
    fig.update_xaxes(title="Knoten (gesetzte Steine)")
    fig.update_yaxes(title="Nummerierungen")
    return _base(fig, 260)


def min_tree_table(rows):
    return pd.DataFrame([{"Brett": f"{r['rows']}×{r['cols']} ohne zwei Felder einer Farbe",
                          "Standardregel (Knoten)": fmt_int(r["search"]),
                          "bestes Item an jedem Zustand (Knoten)": "nicht fertig" if r["min"] is None else fmt_int(r["min"]),
                          "mit Merken (Knoten / Zustände)": f"{fmt_int(r['memo_nodes'])} / {fmt_int(r['memo_states'])}"}
                         for r in rows])


# ------------------------------------------------------------------------------------------------------------- Experiment 2

def build_effort(sizes, plain: dict, memo: dict, cdcl: dict, selected: int):
    """Drei getrennte Felder mit eigener Achse und Einheit: Knoten (ohne und mit Merken), gemerkte Zustände, Konflikte."""
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Suche: Knoten", "Merken: gemerkte Zustände",
                                                        "CDCL: Konflikte"), horizontal_spacing=0.08)
    labels = [f"{n}×{n}" for n in sizes]
    done = [n for n in sizes if str(n) in plain and not plain[str(n)]["aborted"]]
    fig.add_trace(go.Scatter(x=[f"{n}×{n}" for n in done], y=[plain[str(n)]["nodes"] for n in done], mode="lines+markers",
                             name="ohne Merken", line=dict(color=C.COLOR_BAR_ALT, width=2), marker=dict(size=9)), 1, 1)
    cut = [n for n in sizes if str(n) in plain and plain[str(n)]["aborted"]]
    if cut:
        fig.add_trace(go.Scatter(x=[f"{n}×{n}" for n in cut], y=[plain[str(n)]["nodes"] for n in cut], mode="markers",
                                 name="ohne Merken, abgebrochen", marker=dict(size=11, symbol="triangle-up-open",
                                                                              color=C.COLOR_BAR_ALT)), 1, 1)
    fig.add_trace(go.Scatter(x=labels, y=[memo[str(n)]["nodes"] for n in sizes], mode="lines+markers", name="mit Merken",
                             line=dict(color=C.COLOR_BAR, width=2), marker=dict(size=9)), 1, 1)
    fig.add_trace(go.Scatter(x=labels, y=[memo[str(n)]["states"] for n in sizes], mode="lines+markers",
                             name="Zustände", line=dict(color=C.COLOR_BAR, width=2, dash="dot"), marker=dict(size=9),
                             showlegend=False), 1, 2)
    solved = [n for n in sizes if str(n) in cdcl]
    values = [cdcl[str(n)] for n in solved]
    fig.add_trace(go.Scatter(x=[f"{n}×{n}" for n in solved], y=[v["median"] for v in values], mode="lines+markers",
                             name="CDCL (Median, Spanne)", line=dict(color=C.COLOR_ACCENT, width=2), marker=dict(size=9),
                             error_y=dict(type="data", symmetric=False, array=[v["high"] - v["median"] for v in values],
                                          arrayminus=[v["median"] - v["low"] for v in values])), 1, 3)
    for col in (1, 2, 3):
        fig.update_yaxes(type="log", row=1, col=col)
        fig.update_xaxes(categoryorder="array", categoryarray=labels, row=1, col=col)
        fig.add_vline(x=sizes.index(selected), line_color="rgba(128,128,128,0.35)", line_width=8, row=1, col=col)
    _base(fig, 330, legend=True)
    fig.update_layout(margin=dict(l=10, r=10, t=30, b=10))
    return fig


# ------------------------------------------------------------------------------------------------------------- Experiment 4

def histogram_bins(values) -> list[int]:
    return [sum(1 for v in values if v >= low and (high is None or v <= high)) for low, high, _ in BIN_EDGES]


def build_hole_distribution(values: dict):
    """Wie viele Bretter je Knotenklasse: unlösbar mit Feld ohne Nachbarn, übrige unlösbare, lösbare (erste Lösung)."""
    labels = [label for _, _, label in BIN_EDGES]
    groups = (("unlösbar, Feld ohne Nachbarn", values["isolated_nodes"], C.COLOR_BAR_ALT),
              ("unlösbar, übrige", values["unsolvable_nodes"], C.COLOR_ITEM),
              ("lösbar, bis zur ersten Lösung", values["solvable_nodes"], C.COLOR_BAR))
    fig = go.Figure()
    for name, data, colour in groups:
        fig.add_trace(go.Bar(x=labels, y=histogram_bins(data), name=name, marker_color=colour))
    fig.update_xaxes(title="Knoten je Brett")
    fig.update_yaxes(title="Bretter")
    fig.update_layout(barmode="group")
    _base(fig, 320, legend=True)
    fig.update_layout(legend=dict(orientation="h", y=1.15))
    return fig


def hole_table(rows):
    def cell(median, largest):
        return "keine" if median is None else f"{fmt_int(median)} / {fmt_int(largest)}"

    return pd.DataFrame([{"Brett, Löcher je Farbe": f"{r['n']}×{r['n']}, {r['k']}",
                          "unlösbar von 500": str(r["unsolvable"]),
                          "davon Feld ohne Nachbarn (0 Knoten)": str(r["unsolvable_isolated"]),
                          "übrige unlösbare: Knoten Median / größter": cell(r["rest_median"], r["rest_max"]),
                          "lösbare, erste Lösung: Median / größter": cell(r["solvable_median"], r["solvable_max"])}
                         for r in rows])


# ------------------------------------------------------------------------------------------------------------- Experiment 5

def region_table(values: dict, mode_labels: dict):
    return pd.DataFrame([{"Prüfung": label, "Knoten": fmt_int(values[key]["nodes"]),
                          "abgeschnittene Teilbäume": fmt_int(values[key]["cut"]),
                          "Prüf-Feldbesuche": fmt_int(values[key]["visits"]),
                          "Lösungen": fmt_int(values[key]["solutions"])} for key, label in mode_labels.items()])


# ------------------------------------------------------------------------------------------------------------- Experiment 6

def fraction_label(numerator: int, denominator: int) -> str:
    value = Fraction(numerator, denominator)
    return str(value.numerator) if value.denominator == 1 else f"{value.numerator}/{value.denominator}"


def build_graph(graph: dict):
    """Der Graph mit einer von Hand gerechneten Lösung der LP als Kantenbeschriftung; Kantendicke nach dem Wert."""
    pos = graph["pos"]
    denominator = graph["denominator"]
    fig = go.Figure()
    for k, (a, b) in enumerate(graph["edges"]):
        value = graph["hand"][k]
        fig.add_trace(go.Scatter(x=[pos[a][0], pos[b][0]], y=[pos[a][1], pos[b][1]], mode="lines",
                                 line=dict(color=C.COLOR_BAR if value else "rgba(128,128,128,0.6)",
                                           width=1 + 5 * value / denominator, dash="solid" if value else "dot"),
                                 hoverinfo="skip", showlegend=False))
    for k, (a, b) in enumerate(graph["edges"]):
        fig.add_annotation(x=(pos[a][0] + pos[b][0]) / 2, y=(pos[a][1] + pos[b][1]) / 2,
                           text=fraction_label(graph["hand"][k], denominator), showarrow=False,
                           bgcolor="rgba(255,255,255,0.9)", font=dict(size=12, color="#111"))
    fig.add_trace(go.Scatter(x=[p[0] for p in pos], y=[p[1] for p in pos], mode="markers+text",
                             text=[str(i) for i in range(graph["vertices"])], textfont=dict(color="#fff", size=12),
                             marker=dict(size=24, color=C.COLOR_STONE_LINE), hoverinfo="skip", showlegend=False))
    xs, ys = [p[0] for p in pos], [p[1] for p in pos]
    fig.add_trace(go.Scatter(x=[min(xs) - 0.35, max(xs) + 0.35], y=[min(ys) - 0.35, max(ys) + 0.35], mode="markers",
                             marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False, constrain="domain")
    fig.update_yaxes(visible=False, scaleanchor="x", constrain="domain")
    return _base(fig, 380)
