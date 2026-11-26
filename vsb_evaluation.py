"""Verdikte als reine Funktionen (Art, Text) aus gerechneten Werten, dazu die Zahlformate. Die App ruft
`getattr(st, Art)(Text)`. Jede Zahl im Verdikt kommt aus den Argumenten; ein Fall ohne Wirkung meldet keine Wirkung."""

from __future__ import annotations

from typing import Sequence


def fmt_int(n: int) -> str:
    """Ganzzahl mit Leerzeichen als Tausendertrenner."""
    return f"{n:,}".replace(",", " ")


def fmt_dec(x: float, places: int = 1) -> str:
    return f"{x:.{places}f}".replace(".", ",")


def plural(n: int, one: str, many: str) -> str:
    return f"{fmt_int(n)} {one if n == 1 else many}"


def saving_percent(base: int, value: int) -> float:
    """Ersparnis gegenüber `base` in Prozent von `base`; ohne Ausgangswert 0."""
    return 0.0 if base <= 0 else 100.0 * (base - value) / base


def median_value(values: Sequence[int]) -> int:
    """Median; bei gerader Zahl der abgerundete Mittelwert der beiden mittleren Werte."""
    ordered = sorted(values)
    if not ordered:
        raise ValueError("keine Werte")
    middle = len(ordered) // 2
    return ordered[middle] if len(ordered) % 2 else (ordered[middle - 1] + ordered[middle]) // 2


# ------------------------------------------------------------------------------------------------------------- Kernfrage

def verdict_core(n: int, nodes: int, aborted: bool, colors: Sequence[int], lp_feasible: bool) -> tuple[str, str]:
    """Die Suche (Standardregel, spaltenweise nummeriert) neben dem Zählen der Farben."""
    zeros, ones = colors
    if zeros == ones:
        return "info", f"Beide Farben haben {fmt_int(zeros)} Felder: das Zählen der Farben entscheidet hier nichts."
    count = (f"**{fmt_int(zeros)} Felder der einen und {fmt_int(ones)} der anderen Farbe**, jedes Domino deckt eines von "
             f"jeder: eine Pflasterung gibt es nicht")
    lp = " Die LP ist ebenfalls unzulässig." if not lp_feasible else ""
    if aborted:
        return "warning", (f"{count}.{lp} Die Suche hat nach {fmt_int(nodes)} Knoten abgebrochen und selbst **nichts "
                           f"entschieden**.")
    return "success", (f"{count}.{lp} Die Suche setzt beim {n}×{n}-Brett **{fmt_int(nodes)} Steine**, bevor sie dasselbe "
                       f"weiß (Standardregel, Felder spaltenweise nummeriert).")


# ------------------------------------------------------------------------------------------------------------- Experiment 1

def verdict_search(n: int, numbering: str, seed: int, nodes: int, solutions: int, aborted: bool, column_nodes: int,
                   distribution: Sequence[int]) -> tuple[str, str]:
    """`distribution`: Knotenzahlen über die zufälligen Nummerierungen (alle zu Ende gesucht)."""
    if aborted:
        return "warning", f"Nach {fmt_int(nodes)} Knoten abgebrochen: **nicht entschieden**."
    name = "spaltenweise nummeriert" if numbering == "spalten" else f"zufällig nummeriert (Zufalls-Seed {seed})"
    if solutions:
        head = f"**{n}×{n}, {name}:** {fmt_int(solutions)} Lösungen nach {fmt_int(nodes)} gesetzten Steinen."
    else:
        head = (f"**{n}×{n}, {name}: {fmt_int(nodes)} gesetzte Steine, keine Pflasterung.**")
    low, high, middle = min(distribution), max(distribution), median_value(distribution)
    below = sum(v < column_nodes for v in distribution)
    above = sum(v > column_nodes for v in distribution)
    if numbering != "spalten":
        head += f" Spaltenweise nummeriert sind es {fmt_int(column_nodes)}."
    spread = (f" Über {len(distribution)} zufällige Nummerierungen: {fmt_int(low)} bis {fmt_int(high)} Knoten, Median "
              f"{fmt_int(middle)}; ")
    if below == len(distribution):
        spread += f"alle unter den {fmt_int(column_nodes)} der spaltenweisen."
    elif above == len(distribution):
        spread += f"alle über den {fmt_int(column_nodes)} der spaltenweisen."
    else:
        spread += f"gegen die {fmt_int(column_nodes)} der spaltenweisen: {below}-mal darunter, {above}-mal darüber."
    return "info", head + spread


def verdict_min_tree(rows: Sequence[dict]) -> tuple[str, str]:
    """Standardregel gegen den kleinstmöglichen Baum (nur vorgerechnete kleine Bretter)."""
    equal = [r for r in rows if r["min"] == r["search"]]
    smaller = [r for r in rows if r["min"] is not None and r["min"] < r["search"]]
    parts = []
    if equal:
        parts.append("Bei " + ", ".join(f"{r['rows']}×{r['cols']}" for r in equal)
                     + " ist die Standardregel so gut wie die beste Item-Wahl an jedem Zustand")
    if smaller:
        parts.append(("bei " if parts else "Bei ") + " und ".join(
            f"{r['rows']}×{r['cols']} braucht die beste Wahl {fmt_int(r['min'])} statt {fmt_int(r['search'])} Knoten"
            for r in smaller))
    if not parts:
        return "info", "Für diese Bretter ist kein kleinster Baum berechnet."
    return "info", ("; ".join(parts) + ". Wie der kleinste Baum mit der Brettgröße wächst, ist nicht gemessen.")


# ------------------------------------------------------------------------------------------------------------- Experiment 2

def verdict_memo_cdcl(n: int, plain: dict | None, memo: dict, cdcl: dict | None, memo_sizes: Sequence[int],
                      cdcl_sizes: Sequence[int]) -> tuple[str, str]:
    """`plain`: Suche ohne Gedächtnis (None: nicht gerechnet), `cdcl`: Konflikte der Löser-Seeds (None: nicht gerechnet).
    Knoten, Zustände und Konflikte sind verschiedene Einheiten und werden nie gegeneinander gerechnet."""
    if memo["aborted"]:
        return "warning", "Der Merkspeicher ist voll: nicht entschieden."
    text = f"**{n}×{n}, spaltenweise nummeriert:** "
    if plain is None:
        text += "Die Suche ohne Gedächtnis ist für diese Größe nicht gerechnet. "
    elif plain["aborted"]:
        text += (f"Ohne Gedächtnis bricht die Suche nach {fmt_int(plain['nodes'])} Knoten ohne Ergebnis ab. ")
    else:
        text += f"Ohne Gedächtnis **{fmt_int(plain['nodes'])} Knoten**. "
    kind = "alle ohne Lösung" if memo["dead"] == memo["states"] else f"davon {fmt_int(memo['dead'])} ohne Lösung"
    text += (f"Mit Merken **{fmt_int(memo['nodes'])} Knoten** bei {fmt_int(memo['states'])} gemerkten Zuständen ({kind}). ")
    if cdcl is None:
        text += "Der CDCL-Löser ist für diese Größe nicht gerechnet. "
    elif cdcl["median"] is None:
        text += "Mindestens ein Lauf des CDCL-Lösers ist unentschieden. "
    else:
        text += (f"Der kleine CDCL-Löser: im Median **{fmt_int(cdcl['median'])} Konflikte** ({fmt_int(cdcl['low'])} bis "
                 f"{fmt_int(cdcl['high'])}, {len(cdcl['conflicts'])} Löser-Seeds). ")
    grow = f"Beim Merken wachsen die gemessenen Knotenzahlen bis {max(memo_sizes)}×{max(memo_sizes)} weiter"
    grow += f", beim CDCL-Löser die Konflikte bis {max(cdcl_sizes)}×{max(cdcl_sizes)}."
    return "info", text + grow + " Knoten und Konflikte werden nicht verglichen."


# ------------------------------------------------------------------------------------------------------------- Experiment 3

def verdict_certificate(values: dict) -> tuple[str, str]:
    """Was die Farbzahlen sagen, was die Menge S sagt und was die LP meldet; `values` aus `certificate_values`."""
    zeros, ones = values["colors"]
    hall = values["hall"]
    lp_word = "zulässig" if values["lp_feasible"] else "unzulässig"
    if values["solvable"]:
        if hall is not None or not values["lp_feasible"]:
            return "error", "Widerspruch: lösbar, aber eine Menge S oder die LP sagen unlösbar."
        vertex = f" mit einer {values['lp_vertex']}en Ecklösung" if values["lp_vertex"] else ""
        return "success", (f"**Lösbar:** das größte Matching deckt alle {fmt_int(values['cells'])} Felder, eine Menge S mit "
                           f"weniger Nachbarn als Feldern gibt es nicht. Die LP ist {lp_word}{vertex}.")
    if hall is None or not hall["valid"] or values["lp_feasible"]:
        return "error", "Widerspruch: unlösbar, aber kein gültiges Zertifikat oder eine zulässige LP."
    size, near = len(hall["s"]), len(hall["n"])
    proof = (f"Die Menge S mit **{plural(size, 'Feld', 'Feldern')}** einer Farbe hat nur **{plural(near, 'Nachbarfeld', 'Nachbarfelder')}**: "
             f"y = +1 auf S, −1 auf N(S) ergibt yᵀa ≤ 0 für jede der {fmt_int(values['options'])} Dominolagen und "
             f"yᵀ1 = {size} − {near} = {hall['total']} > 0. Die LP ist {lp_word}.")
    if zeros != ones:
        return "success", (f"**Unlösbar. Farben {fmt_int(zeros)} und {fmt_int(ones)}:** hier genügt schon das Farbargument "
                           f"(y = ±1 auf allen Feldern, yᵀa = 0, yᵀ1 = {values['color_total']}). " + proof)
    if size == 1:
        return "success", (f"**Unlösbar, obwohl die Farben ausgeglichen sind ({fmt_int(zeros)}/{fmt_int(ones)}):** ein Feld "
                           f"hat keinen Nachbarn. " + proof)
    return "success", (f"**Unlösbar, obwohl die Farben ausgeglichen sind ({fmt_int(zeros)}/{fmt_int(ones)}):** das "
                       f"Farbargument sagt nichts. " + proof)


# ------------------------------------------------------------------------------------------------------------- Experiment 4

def verdict_holes(n: int, k: int, split: dict, mutilated_nodes: int) -> tuple[str, str]:
    """`split` aus `vsb_holes.split`; `mutilated_nodes`: Knoten des verstümmelten Bretts gleicher Größe."""
    head = f"**{n}×{n}, je {k} Löcher je Farbe:** {split['unsolvable']} von {split['count']} Brettern unlösbar"
    if split["aborted"]:
        return "warning", head + f"; {split['aborted']} nach dem Knotenbudget nicht entschieden."
    if not split["unsolvable"]:
        return "info", head + ". In dieser Folge gibt es nichts Unlösbares zu vergleichen."
    iso = split["unsolvable_isolated"]
    rest = split["unsolvable"] - iso
    head += f", {iso} davon mit einem Feld ohne Nachbarn"
    if rest == 0:
        return "info", head + " (die Suche braucht dann 0 Knoten). Andere unlösbare Bretter gibt es in dieser Folge nicht."
    head += (f" (die Suche braucht dann 0 Knoten); die übrigen {rest} brauchen im Median {fmt_int(split['rest_median'])} "
             f"Knoten, höchstens {fmt_int(split['rest_max'])}.")
    if split["rest_max"] >= mutilated_nodes:
        return "warning", head + (f" In dieser Folge ist mindestens ein unlösbares Brett so aufwendig wie das verstümmelte "
                                  f"mit {fmt_int(mutilated_nodes)} Knoten (spaltenweise nummeriert).")
    return "success", head + (f" Keines kommt an die {fmt_int(mutilated_nodes)} Knoten des verstümmelten {n}×{n}-Bretts "
                              f"(spaltenweise nummeriert) heran. **Unlösbar ist hier nicht gleich schwer.**")


# ------------------------------------------------------------------------------------------------------------- Experiment 5

def verdict_region(values: dict) -> tuple[str, str]:
    """Die drei Fassungen eines Bretts aus `region_values`."""
    base, parity, colour = values["keine"], values["paritaet"], values["farbe"]
    if len({base["solutions"], parity["solutions"], colour["solutions"]}) != 1:
        return "error", "Die Prüfungen ändern die Lösungszahl: das darf nicht sein."
    if base["aborted"] or parity["aborted"] or colour["aborted"]:
        return "warning", "Mindestens eine Fassung ist nicht zu Ende gesucht."
    if parity["cut"] == 0 and colour["cut"] == 0:
        return "info", (f"**Keine Prüfung schneidet etwas ab:** in allen drei Fassungen {fmt_int(base['nodes'])} Knoten und "
                        f"{fmt_int(base['solutions'])} Lösungen. Der Prüfaufwand ({fmt_int(colour['visits'])} "
                        f"Feldbesuche) bringt hier nichts.")
    parity_text = (f"Bei spaltenweiser Nummerierung braucht die Suche mit Parität {fmt_int(parity['nodes'])} statt "
                   f"{fmt_int(base['nodes'])} Knoten "
                   f"({fmt_dec(saving_percent(base['nodes'], parity['nodes']))} % weniger) für "
                   f"{fmt_int(parity['visits'])} Prüf-Feldbesuche.")
    if colour["nodes"] == 0 and colour["first_cut"] == []:
        return "success", ("**Die Farbprüfung entscheidet schon am Start (0 Knoten):** dort ist sie das Farbargument selbst. "
                           + parity_text)
    return "info", (f"**Der Start ist farblich ausgeglichen:** mit der Farbprüfung bleiben {fmt_int(colour['nodes'])} von "
                    f"{fmt_int(base['nodes'])} Knoten ({fmt_dec(saving_percent(base['nodes'], colour['nodes']))} % "
                    f"weniger) für {fmt_int(colour['visits'])} Prüf-Feldbesuche. " + parity_text)


# ------------------------------------------------------------------------------------------------------------- Experiment 6

def verdict_graph(vertices: int, solutions: int, lp_feasible: bool, vertex_kind: str | None, nodes: int) -> tuple[str, str]:
    """LP, Zahl der Lösungen und Suchknoten eines Graphen. `vertex_kind`: Klasse der HiGHS-Ecke."""
    if solutions == 0 and lp_feasible:
        odd = " Die Eckenzahl ist ungerade, das sieht man auch ohne LP." if vertices % 2 else ""
        return "warning", (f"**LP zulässig, aber keine Überdeckung:** die LP-Relaxation sagt hier nichts über die "
                           f"Unlösbarkeit. Die Suche braucht {plural(nodes, 'Knoten', 'Knoten')}: eine Lücke der LP heißt "
                           f"nicht, dass die Suche schwer ist.{odd}")
    if solutions == 0:
        return "success", f"**LP unzulässig und keine Überdeckung:** die LP beweist es. Die Suche braucht {nodes} Knoten."
    if not lp_feasible:
        return "error", "Es gibt eine Überdeckung, aber die LP ist unzulässig: das darf nicht sein."
    half = (f" HiGHS liefert hier eine {vertex_kind}e Ecklösung: „LP zulässig“ sagt dann nicht, ob es eine ganze Lösung "
            f"gibt." if vertex_kind != "ganzzahlig" else " HiGHS liefert hier eine ganzzahlige Ecklösung.")
    return "info", (f"**{plural(solutions, 'Überdeckung', 'Überdeckungen')}**, gefunden mit {nodes} Knoten; die LP ist "
                    f"zulässig." + half)
