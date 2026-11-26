"""Was die Suche nicht sieht: das verstümmelte Schachbrett - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Sechs Experimente: die Suche am verstümmelten Brett, Merken und Klausellernen, ein Beweis in ±1, ob unlösbar gleich
schwer ist, eine Zusatzprüfung in der Suche und wo die LP nicht reicht. Kern der Suche: vsb_core.py (Standardbibliothek).

Lauffähig mit: streamlit run app.py
"""

import json

import streamlit as st

import vsb_constants as C
import vsb_runs as R
import vsb_visualization as V
from vsb_board import color_counts, isolated_cells
from vsb_core import DEAD, build_masks, is_exact_cover, solve
from vsb_evaluation import (fmt_dec, fmt_int, median_value, verdict_certificate, verdict_core, verdict_graph,
                            verdict_holes, verdict_memo_cdcl, verdict_min_tree, verdict_region, verdict_search)
from vsb_layout import dunkles_design, kopf_css
from vsb_lp import classify_vertex, lp_status
from vsb_pdf_export import build_pdf
from vsb_presets import (bounds, init_session_state_defaults, load_permalink_settings, randomize_hole_seed,
                         randomize_numbering_seed, reset_step, sidebar_presets, sync_query_params, SETTING_SPECS)
from vsb_region import free_regions

st.set_page_config(page_title="Was die Suche nicht sieht – Sebastian Hanisch", layout="wide")

REPO = "https://github.com/sebastian-hanisch/"
PLOT = {"config": {"displayModeBar": False}}


@st.cache_data(show_spinner=False)
def tables():
    return json.loads(C.TABLES_PATH.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def search_values(n, numbering, seed):
    """Vollständige Suche: bei n <= 6 live, beim 8×8 aus den Tabellen."""
    if n in C.SEARCH_LIVE:
        return R.search_values(R.numbering_puzzle(n, numbering, seed))
    if numbering == "spalten":
        return tables()["suche"][str(n)]
    return tables()["nummern"][str(n)][seed]


@st.cache_data(show_spinner=False)
def path(n, numbering, seed, chosen):
    puzzle = R.numbering_puzzle(n, numbering, seed)
    return puzzle, R.path_steps(puzzle, list(chosen))


@st.cache_data(show_spinner=False)
def plain_values(n):
    if n in C.SEARCH_LIVE:
        return R.plain_row(n)
    return tables()["suche"].get(str(n))


@st.cache_data(show_spinner=False)
def memo_values(n):
    if n in C.MEMO_LIVE:
        return R.memo_row(R.board_for(f"v{n}"))
    return tables()["merken"][str(n)]


@st.cache_data(show_spinner=False)
def cdcl_values(n):
    if n in C.CDCL_LIVE:
        return R.cdcl_row(R.board_for(f"v{n}"))
    return tables()["cdcl"].get(str(n))


@st.cache_data(show_spinner=False)
def board(key):
    return R.board_for(key)


@st.cache_data(show_spinner=False)
def certificate(key):
    return R.certificate_values(R.board_for(key))


@st.cache_data(show_spinner=False)
def holes(n, k, seed, count):
    return R.hole_values(n, k, seed, count)


@st.cache_data(show_spinner=False)
def hole_pick_number(key):
    n, k = C.E3_HOLE_SETTING
    return R.first_hole_board(n, k, C.hole_row_seed(n, k), C.E3_HOLE_PICKS[key])[0]


@st.cache_data(show_spinner=False)
def region(key):
    if key in C.E5_FROZEN:
        return tables()["gebiet"][key]
    return R.region_values(key)


@st.cache_data(show_spinner=False)
def graph_values(key):
    graph = C.GRAPHS[key]
    from vsb_board import graph_problem

    problem = graph_problem(graph["vertices"], graph["edges"])
    result = solve(problem, store_limit=None)
    lp = lp_status(problem)
    return {"solutions": result.solutions, "nodes": result.nodes, "lp": lp.feasible,
            "vertex": classify_vertex(lp.x) if lp.feasible else None, "found": list(result.found)}


def show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


def check_selection(puzzle, stones):
    """Unabhängiger Prüfer vor der Anzeige: die gezeigten Steine überlappen nicht."""
    used = [i for o in stones for i in puzzle.problem.options[o]]
    if len(used) != len(set(used)):
        st.error("Prüfung fehlgeschlagen: zwei gezeigte Steine liegen auf demselben Feld.")


def cell_name(cell):
    return f"Zeile {cell[0] + 1}, Spalte {cell[1] + 1}"


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in vsb_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Was die Suche nicht sieht: das verstümmelte Schachbrett")
st.markdown(
    """
Einem Schachbrett fehlen zwei **gegenüberliegende Ecken**. Lässt es sich noch mit **Dominosteinen** pflastern, jedes Feld
genau einmal? Nein, und ein Blick auf die **Farben** beweist es. **Algorithmus X** dagegen sieht diese Summe nicht und
probiert Steine, bis kein Weg mehr offen ist. Hier ist zu sehen, wie viel Arbeit das ist, was **Merken** und
**Klausellernen** daran ändern, welches andere Argument genügt und warum **unlösbar** allein noch nicht **schwer** heißt.

Weiter unten: sechs **🔬 Experimente**, der Abschnitt **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische
Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/verstuemmeltes-schachbrett-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Einem Schachbrett fehlen zwei gegenüberliegende Ecken. Passen Dominosteine so darauf, dass jedes Feld genau einmal bedeckt ist? Jeder Stein deckt ein dunkles und ein helles Feld. Beide fehlenden Ecken haben aber dieselbe Farbe. Eine Farbe ist also in der Überzahl, und damit steht fest: Es geht nicht.

Eine Suche, die Steine legt und bei Sackgassen zurücknimmt, zählt die Farben nicht zusammen. Sie muss probieren, bis kein Weg mehr offen ist. Die Demo zeigt, wie viel Arbeit das ist, was ein Gedächtnis und eine zusätzliche Prüfung ändern, wann auch die Farben nichts verraten und warum **unlösbar** allein noch nicht **schwer** heißt.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/verstuemmeltes-schachbrett-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert Algorithmus X am Brett", expanded=True):
    st.markdown(
        """
Jedes Feld ist ein **Item**, jede mögliche Lage eines Dominosteins eine **Option** mit zwei Items (so nennt es Knuth;
OR-Texte führen Items als **Zeilen** und Optionen als **Spalten**). Eine Pflasterung ist eine Auswahl von Optionen, in der
jedes Feld genau einmal vorkommt. Algorithmus X wählt ein offenes Feld mit den **wenigsten wählbaren Lagen** (bei
Gleichstand das mit der kleinsten Nummer), legt die Lagen nacheinander, streicht alles Kollidierende und nimmt wieder
zurück. Hat ein Feld keine Lage mehr, ist das eine **Sackgasse**. **Knoten** = gesetzte Steine, ohne den Start. Die Felder
sind **spaltenweise** nummeriert, je Feld zuerst die Lage nach unten, dann die nach rechts.
        """
    )
    st.markdown(
        """
| Verfahren in dieser Demo | Was es tut |
|---|---|
| Algorithmus X mit der **Standardregel** | die Suche oben (kürzeste Liste zuerst) |
| **Merken** (Zählen mit Gedächtnis) | dieselbe Suche, die sich je Menge belegter Felder die Zahl der Pflasterungen darunter merkt und diese Menge nicht noch einmal durchsucht |
| **CDCL-Löser** (Klausellernen) | das Brett als Erfüllbarkeitsaufgabe: je Feld „mindestens ein Stein“ und für je zwei Lagen eines Feldes „nicht beide“; aus jeder Sackgasse lernt er eine neue Klausel. Gezählt werden **Konflikte** |
| **LP-Relaxation** | ein Stein darf anteilig liegen (Werte zwischen 0 und 1), jedes Feld bekommt zusammen genau 1; gemeldet wird nur **zulässig** oder **unzulässig** |
| **Matching und Hall-Menge** | größtmögliche Pflasterung als Matching in Polynomzeit; fehlt ein Stein, liefert es eine Menge S gleichfarbiger Felder mit weniger Nachbarfeldern als Feldern |
| **Gebietsprüfung** | nach jedem Stein die freien Felder in zusammenhängende Gebiete zerlegen und prüfen: gerade Feldzahl (**Parität**) oder gleich viele Felder beider Farben (**Farbe je Gebiet**) |

**Vier Zähleinheiten, nie gegeneinander gerechnet:** Suchknoten, gemerkte Zustände, Konflikte und Prüf-Feldbesuche. Die LP
sagt nur zulässig oder unzulässig.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.caption("Die Regler stehen direkt bei den Experimenten.")

# --- Kernfrage --------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Was sieht eine Zählung, was die Suche nicht sieht?")
core_n = st.session_state["e1_n"]
core_search = search_values(core_n, "spalten", 0)
core_cert = certificate(f"v{core_n}")
core_memo = memo_values(core_n)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Suche, spaltenweise: Knoten", fmt_int(core_search["nodes"]))
m2.metric("mit Merken: Knoten", fmt_int(core_memo["nodes"]))
m3.metric("Felder je Farbe", f"{core_cert['colors'][0]} / {core_cert['colors'][1]}")
m4.metric("LP-Relaxation", "zulässig" if core_cert["lp_feasible"] else "unzulässig")
core_verdict = verdict_core(core_n, core_search["nodes"], core_search["aborted"], core_cert["colors"],
                            core_cert["lp_feasible"])
show(core_verdict)
st.caption(f"{core_n}×{core_n}-Brett ohne zwei gegenüberliegende Ecken (Brettgröße aus Experiment 1)"
           + (", Suche vorgerechnet." if core_n not in C.SEARCH_LIVE else "."))
if st.button("PDF mit diesem Ergebnis erstellen", key="pdf_button"):
    rows = [("Suche (Standardregel, spaltenweise): Knoten", fmt_int(core_search["nodes"])),
            ("mit Merken: Knoten", fmt_int(core_memo["nodes"])),
            ("mit Merken: gemerkte Zustände", fmt_int(core_memo["states"])),
            ("Felder je Farbe", f"{core_cert['colors'][0]} / {core_cert['colors'][1]}"),
            ("LP-Relaxation", "zulässig" if core_cert["lp_feasible"] else "unzulässig")]
    st.session_state["pdf"] = (core_n, build_pdf(
        "Was die Suche nicht sieht: das verstümmelte Schachbrett", f"{core_n}x{core_n} ohne zwei gegenüberliegende Ecken",
        core_verdict[1], rows, "Knoten = gesetzte Steine ohne den Start; Standardregel: kürzeste Liste, bei Gleichstand "
        "die kleinste Feldnummer; Felder spaltenweise nummeriert."))
if st.session_state.get("pdf", (None, None))[0] == core_n:
    st.download_button("PDF herunterladen", st.session_state["pdf"][1], file_name=f"verstuemmeltes-brett-{core_n}.pdf",
                       mime="application/pdf", key="pdf_download")

st.markdown("---")

# --- Experiment 1: die Suche -----------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Die Suche am verstümmelten Brett")
col_a, col_b, col_c, col_d = st.columns([1.5, 1.6, 1.3, 1.2])
with col_a:
    e1_n = st.radio("Brett", list(C.E1_SIZES), format_func=lambda n: f"{n}×{n}", key="e1_n", horizontal=True,
                    on_change=reset_step)
with col_b:
    e1_num = st.radio("Nummerierung der Felder", list(C.E1_NUMBERINGS), format_func=C.E1_NUMBERINGS.__getitem__,
                      key="e1_num", horizontal=True, on_change=reset_step)
with col_c:
    e1_seed = st.number_input("Zufalls-Seed der Nummerierung", *bounds("e1_seed"), key="e1_seed", step=1,
                              on_change=reset_step,
                              help="Bei „zufällig“ legt er die Nummern fest; im Diagramm unten ist er immer markiert.")
with col_d:
    st.button("🎲 Neuer Zufalls-Seed", key="e1_seed_button", on_click=randomize_numbering_seed)

values = search_values(e1_n, e1_num, int(e1_seed))
distribution = [row["nodes"] for row in tables()["nummern"][str(e1_n)]]
column_nodes = search_values(e1_n, "spalten", 0)["nodes"]
positions = values["depth"] + 1
if st.session_state["e1_step"] > positions:
    st.session_state["e1_step"] = positions
step = st.slider("Schritt bis zur tiefsten Teilpflasterung", 1, max(positions, 2), key="e1_step",
                 help="Der Weg vom leeren Brett zur ersten Teilpflasterung mit den meisten Steinen, die die Suche "
                      "überhaupt erreicht. Schritt 1 ist das leere Brett, jeder weitere Schritt legt einen Stein.")
step = min(step, positions)
walk_puzzle, way = path(e1_n, e1_num, int(e1_seed), tuple(values["chosen"]))
here = way[step - 1]
stones = values["chosen"][:step - 1]
check_selection(walk_puzzle, stones)
free = [cell for i, cell in enumerate(walk_puzzle.cells) if not here["covered"] >> i & 1]
zeros, ones = color_counts(free)
col_left, col_right = st.columns([2, 1])
with col_left:
    st.plotly_chart(V.build_board(walk_puzzle, stones, item=here["item"]), width="stretch",
                    key=f"e1_board_{e1_n}_{e1_num}_{e1_seed}_{step}", **PLOT)
with col_right:
    st.metric("liegende Steine", f"{len(stones)} von {len(walk_puzzle.cells) // 2} nötigen")
    st.metric("freie Felder je Farbe", f"{zeros} / {ones}")
    st.metric("meiste Steine in der ganzen Suche", str(values["depth"]))
if here["item"] is None:
    what = "alle Felder sind belegt"
elif here["kind"] == DEAD:
    what = f"das Feld {cell_name(walk_puzzle.cells[here['item']])} (rot) hat keine wählbare Lage mehr: **Sackgasse**"
else:
    word = "erzwungen" if here["length"] == 1 else "Verzweigung"
    what = (f"die Suche wählt das Feld {cell_name(walk_puzzle.cells[here['item']])} (rot) mit {here['length']} "
            f"Lage{'n' if here['length'] != 1 else ''}: **{word}**")
st.markdown(f"**Schritt {step} von {positions}:** {what}.")
if values["state"] == positions:
    reached = ("Diese Teilpflasterung erreicht die Suche gleich beim ersten Abstieg, ohne vorher einen Stein "
               "zurückzunehmen.")
else:
    reached = (f"Diese Teilpflasterung erreicht die Suche erstmals im Zustand {fmt_int(values['state'])} von "
               f"{fmt_int(values['nodes'] + 1)}.")
st.caption(f"{reached} So viele Steine liegen in {fmt_int(values['states_at_depth'])} "
           f"{'Zustand' if values['states_at_depth'] == 1 else 'Zuständen'} der ganzen Suche. "
           "Dunkle und helle Felder sind die beiden Farben, graue Kreuze fehlende Felder. Die freien Felder behalten in "
           "jedem Schritt dieselbe Farbdifferenz 2: jeder Stein deckt eines von jeder Farbe."
           + (" Die 8×8-Suche ist vorgerechnet (tools/vsb_make_tables.py)." if e1_n == 8 else ""))
if e1_n == 8 and e1_num == "spalten":
    st.caption("Knuth (2000) schreibt, dass seine Suche (DLX) beim 8×8-Brett 13 922 Wege findet, 30 der 31 Steine zu "
               "legen; so viele Zustände mit 30 Steinen zählt auch diese Suche. Das ist nicht die Zahl aller "
               "Möglichkeiten, 30 Dominos zu legen; davon gibt es weit mehr. Seine Updates werden hier nicht gezählt.")
show(verdict_search(e1_n, e1_num, int(e1_seed), values["nodes"], values["solutions"], values["aborted"], column_nodes,
                    distribution))
current = tables()["nummern"][str(e1_n)][int(e1_seed)]["nodes"]
st.plotly_chart(V.build_numbering_distribution(distribution, column_nodes, current), width="stretch",
                key=f"e1_dist_{e1_n}_{e1_seed}", **PLOT)
st.caption(f"Vorgerechnet über die Zufalls-Seeds {C.NUMBERING_SEEDS[0]} bis {C.NUMBERING_SEEDS[-1]}: gestrichelt die "
           f"spaltenweise Nummerierung, orange der Zufalls-Seed {int(e1_seed)} ({fmt_int(current)} Knoten). Die Nummern "
           "entscheiden nur bei gleich langen Listen.")
random_runs = tables()["zufallswahl"]
random_nodes = [row["nodes"] for row in random_runs]
base6 = tables()["suche"]["6"]["nodes"]
st.caption(f"Zum Vergleich ohne Rücksicht auf die Listenlänge (6×6, in jedem Zustand ein zufälliges offenes Feld, "
           f"{len(random_runs)} Zufalls-Seeds, vorgerechnet): {fmt_int(min(random_nodes))} bis "
           f"{fmt_int(max(random_nodes))} Knoten, Median {fmt_int(median_value(random_nodes))}, gegen {fmt_int(base6)} "
           "mit der Standardregel.")
st.markdown("**Wie weit ist die Standardregel von der besten Item-Wahl entfernt?** (kleine Bretter, vorgerechnet)")
min_rows = tables()["baum"]["min"]
st.dataframe(V.min_tree_table(min_rows), hide_index=True, width="stretch")
show(verdict_min_tree(min_rows))
st.caption(f"Welches Item man wann wählen sollte, ist die Frage der Demo [Welches Item zuerst?]({REPO}item-wahl-demo). "
           "Der kleinste Baum ist ohne Gedächtnis gezählt; das Gedächtnis dient nur der Rechnung dahinter.")

st.markdown("---")

# --- Experiment 2: Merken und Lernen ---------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Hilft Merken? Hilft Lernen?")
e2_n = st.radio("Brettgröße", list(C.E2_SIZES), format_func=lambda n: f"{n}×{n}", key="e2_n", horizontal=True)
with st.spinner("Rechne Merken und CDCL (beim 8×8 und 12×12 bis etwa 2 Sekunden) ..."):
    plain = plain_values(e2_n)
    memo = memo_values(e2_n)
    cdcl = cdcl_values(e2_n)
k1, k2, k3, k4 = st.columns(4)
k1.metric("ohne Merken: Knoten", "nicht gerechnet" if plain is None
          else ("> " if plain["aborted"] else "") + fmt_int(plain["nodes"]))
k2.metric("mit Merken: Knoten", fmt_int(memo["nodes"]))
k3.metric("gemerkte Zustände", fmt_int(memo["states"]))
k4.metric("CDCL: Konflikte (Median)", "nicht gerechnet" if cdcl is None else fmt_int(cdcl["median"]))
plain_all = {str(n): plain_values(n) for n in (4, 6, 8, 10)}
cdcl_all = {str(n): tables()["cdcl"][str(n)] for n in C.CDCL_LIVE + C.CDCL_FROZEN}
st.plotly_chart(V.build_effort(list(C.E2_SIZES), plain_all, tables()["merken"], cdcl_all, e2_n), width="stretch",
                key=f"e2_effort_{e2_n}", **PLOT)
show(verdict_memo_cdcl(e2_n, plain, memo, cdcl, [int(n) for n in tables()["merken"]], [int(n) for n in cdcl_all]))
precomputed = []
if e2_n == 8 or e2_n == 10:
    precomputed.append("die Suche ohne Merken")
if e2_n not in C.MEMO_LIVE:
    precomputed.append("das Merken")
if e2_n in C.CDCL_FROZEN:
    precomputed.append("die CDCL-Läufe")
st.caption((f"Vorgerechnet: {', '.join(precomputed)}. " if precomputed else "")
           + "Standardregel, Felder spaltenweise nummeriert. Die drei Felder haben je eine eigene Achse (logarithmisch) und eigene Einheit; Konflikte und Knoten sind "
             "nicht dasselbe. CDCL-Einstellung: Lernen, VSIDS, Phasenspeicher, Neustarts nach der Luby-Folge (Einheit 32), "
             f"direkte Kodierung, {len(C.CDCL_SEEDS)} Löser-Seeds mit Rauschen, keine Abstimmung, keine Vorverarbeitung. "
             "Über andere Löser oder stärkere Schlussweisen sagt das nichts. Unter keinem gemerkten Zustand liegt hier "
             "eine Pflasterung (alle zählen 0).")
st.info(
    "**Was bewiesen ist (nicht hier gemessen):** Für Resolution, die Grundlage heutiger SAT-Löser ohne stärkere "
    "Schlussweisen, ist ein exponentieller Aufwand bewiesen (2^Ω(n), Dantchev und Riis). Gemeint ist das 2n×2n-Brett ohne "
    "zwei gegenüberliegende Ecken; zitiert nach Dantchevs Dissertation (2002), Satz 2.1. Heule, Kiesl und Biere berichten, "
    "dass heutige SAT-Löser an großen Brettern dieser Familie scheitern (exponentielle Laufzeit), stärkere "
    "Beweissysteme aber kurze Beweise haben. Eine Aussage über jede Item-Wahl von Algorithmus X wird hier nicht "
    "getroffen."
)
st.caption(f"Merken ohne Kantenreihenfolge und wann es sich lohnt: [Wann lohnt Merken?]({REPO}ueberdeckung-merken-demo). "
           f"Wie ein CDCL-Löser lernt: [Konfliktlernen]({REPO}konfliktlernen-demo).")

st.markdown("---")

# --- Experiment 3: ein Beweis in ±1 -----------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Ein Beweis in ±1")
col_a, col_b = st.columns([3, 1])
with col_a:
    e3 = st.selectbox("Brett", list(C.E3_BOARDS), format_func=C.E3_BOARDS.__getitem__, key="e3")
with col_b:
    e3_show = st.toggle("S und N(S) einzeichnen", key="e3_show")
cert = certificate(e3)
cert_puzzle = board(e3)
hall = cert["hall"]
s_cells = [tuple(c) for c in hall["s"]] if (hall and e3_show) else []
n_cells = [tuple(c) for c in hall["n"]] if (hall and e3_show) else []
col_left, col_right = st.columns([2.4, 1])
with col_left:
    st.plotly_chart(V.build_board(cert_puzzle, s_cells=s_cells, n_cells=n_cells), width="stretch",
                    key=f"e3_board_{e3}_{e3_show}", **PLOT)
with col_right:
    st.metric("Felder je Farbe", f"{cert['colors'][0]} / {cert['colors'][1]}")
    st.metric("größtes Matching", f"{cert['matching']} von {cert['cells'] // 2} nötigen Steinen")
    st.metric("LP-Relaxation", "zulässig" if cert["lp_feasible"] else "unzulässig")
if e3 in C.E3_HOLE_PICKS:
    n_holes, k_holes = C.E3_HOLE_SETTING
    st.caption(f"Brett Nummer {hole_pick_number(e3) + 1} der Folge aus Experiment 4 ({n_holes}×{n_holes}, je {k_holes} "
               f"Löcher je Farbe, Zufalls-Seed {C.hole_row_seed(n_holes, k_holes)}).")
if hall:
    rows = [{"Gewicht y": "Hall-Menge: +1 auf S, −1 auf N(S), sonst 0", "größte Summe je Domino": str(hall["worst"]),
             "Dominos mit Summe 0": str(hall["zero_options"]), "Dominos mit Summe −1": str(hall["negative_options"]),
             "Summe aller y": f"{len(hall['s'])} − {len(hall['n'])} = {hall['total']}",
             "Beweis der Unlösbarkeit": "ja" if hall["valid"] else "nein"}]
    rows.append({"Gewicht y": "Farbargument: +1 auf der häufigeren Farbe, −1 auf der anderen",
                 "größte Summe je Domino": str(cert["color_worst"]),
                 "Dominos mit Summe 0": str(cert["options"]), "Dominos mit Summe −1": "0",
                 "Summe aller y": str(cert["color_total"]),
                 "Beweis der Unlösbarkeit": "ja" if cert["color_valid"] else "nein"})
    st.dataframe(rows, hide_index=True, width="stretch")
show(verdict_certificate(cert))
st.caption("Orange +1: die Felder von S; blau −1: ihre Nachbarfelder N(S). Jeder Stein, der ein Feld aus S deckt, deckt "
           "auch eines aus N(S); deshalb ist die Summe je Domino nie größer als 0. Das Farbargument ist der Fall S = eine "
           f"ganze Farbe (es steht schon in der [kasteleyn-demo]({REPO}kasteleyn-demo)); das Matching, aus dem S kommt, "
           f"zeigt die [hopcroft-karp-demo]({REPO}hopcroft-karp-demo) ausführlich.")

st.markdown("---")

# --- Experiment 4: unlösbar gleich schwer? ----------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Ist unlösbar gleich schwer?")
st.markdown("Von jeder Farbe fehlen gleich viele zufällige Felder: das **Farbargument sagt hier nie etwas**. Wie schwer "
            "sind die unlösbaren Bretter für die Suche?")
col_a, col_b, col_c, col_d, col_e = st.columns([1.2, 1.6, 1.4, 1.2, 1.6])
with col_a:
    e4_n = st.radio("Brettgröße", list(C.E4_SIZES), format_func=lambda n: f"{n}×{n}", key="e4_n", horizontal=True)
with col_b:
    e4_k = st.slider("Löcher je Farbe k", *bounds("e4_k"), key="e4_k")
with col_c:
    e4_seed = st.number_input("Zufalls-Seed", *bounds("e4_seed"), key="e4_seed", step=1)
with col_d:
    st.button("🎲 Neuer Zufalls-Seed", key="e4_seed_button", on_click=randomize_hole_seed)
with col_e:
    e4_count = st.select_slider("Zahl der Bretter", list(C.E4_COUNTS), key="e4_count")
with st.spinner("Untersuche die Bretter (meist unter 1 Sekunde) ..."):
    hole = holes(e4_n, e4_k, int(e4_seed), e4_count)
split = hole["split"]
h1, h2, h3, h4 = st.columns(4)
h1.metric("unlösbar", f"{split['unsolvable']} von {split['count']}")
h2.metric("davon Feld ohne Nachbarn", str(split["unsolvable_isolated"]))
h3.metric("übrige unlösbare: größte Knotenzahl", "keine" if split["rest_max"] is None else fmt_int(split["rest_max"]))
h4.metric("lösbare: größte Knotenzahl (erste Lösung)",
          "keine" if split["solvable_max"] is None else fmt_int(split["solvable_max"]))
st.plotly_chart(V.build_hole_distribution(hole), width="stretch", key=f"e4_dist_{e4_n}_{e4_k}_{e4_seed}_{e4_count}", **PLOT)
mutilated_nodes = tables()["suche"][str(e4_n)]["nodes"]
show(verdict_holes(e4_n, e4_k, split, mutilated_nodes))
st.caption("Ein Brett: Suche bis zur ersten Lösung bzw. bis zum Beweis, dass es keine gibt (Standardregel, spaltenweise, "
           f"Budget {fmt_int(C.HOLE_BUDGET)} Knoten); lösbar oder nicht entscheidet unabhängig davon das Matching. "
           "Lösbare Bretter suchen nur eine Lösung, unlösbare müssen alles ausschließen: zwei verschiedene Aufgaben.")
st.markdown("**Fünf feste Reihen** (je 500 Bretter, Zufalls-Seed 2610 + n + k, vorgerechnet):")
st.dataframe(V.hole_table(tables()["loecher"]), hide_index=True, width="stretch")
st.info("🪤 **Falle: „Das verstümmelte Brett ist schwer, weil es unlösbar ist.“** Zufällig durchlöcherte unlösbare Bretter "
        "erledigt die Suche in diesen Reihen meist in wenigen Knoten oder sofort. Aufwendig ist für die Suche hier die "
        "Familie der verstümmelten Bretter (samt Flur-Brettern daraus); als Matching-Aufgabe ist sie leicht "
        "(Experiment 3). Auf Zufallsbrettern ist nur Algorithmus X gemessen, Merken und CDCL nicht. Daraus folgt nicht, "
        "dass es keine anderen aufwendigen Bretter gibt.")

st.markdown("---")

# --- Experiment 5: eine Zusatzidee in der Suche -----------------------------------------------------------------------

st.subheader("🔬 Experiment 5: Eine Zusatzidee in der Suche")
st.markdown("Nach jedem gesetzten Stein (und am Start) werden die freien Felder in zusammenhängende Gebiete zerlegt. Eine "
            "Pflasterung braucht in jedem Gebiet eine gerade Zahl (**Parität**) und sogar gleich viele Felder jeder Farbe "
            "(**Farbe je Gebiet**). Beide Bedingungen sind notwendig, die Lösungszahl bleibt gleich.")
col_a, col_b = st.columns([2, 2])
with col_a:
    e5 = st.selectbox("Brett", list(C.E5_BOARDS), format_func=C.E5_BOARDS.__getitem__, key="e5")
with col_b:
    e5_mode = st.radio("Bild für die Prüfung", list(C.E5_MODES), format_func=C.E5_MODES.__getitem__, key="e5_mode",
                       horizontal=True)
with st.spinner("Rechne alle drei Fassungen (bis etwa 1 Sekunde) ..."):
    regions = region(e5)
st.dataframe(V.region_table(regions, C.E5_MODES), hide_index=True, width="stretch")
show(verdict_region(regions))
region_puzzle = board(e5)
cut_state = regions[e5_mode]["first_cut"]
stones = [] if cut_state is None else cut_state
check_selection(region_puzzle, stones)
parts = free_regions(region_puzzle, stones)
st.plotly_chart(V.build_board(region_puzzle, stones, regions=parts), width="stretch", key=f"e5_board_{e5}_{e5_mode}", **PLOT)
if cut_state is None:
    st.caption(f"**{C.E5_MODES[e5_mode]}:** diese Fassung schneidet nichts ab; gezeigt ist der Start mit seinen "
               "Gebieten, je Gebiet die Felder beider Farben (dunkel : hell).")
elif not cut_state:
    st.caption(f"**{C.E5_MODES[e5_mode]}:** schon am Start schlägt die Prüfung fehl; je Gebiet die Felder beider Farben "
               "(dunkel : hell).")
else:
    st.caption(f"**{C.E5_MODES[e5_mode]}:** der erste abgeschnittene Zustand ({len(cut_state)} Steine); farbig die "
               "freien Gebiete, je Gebiet die Felder beider Farben (dunkel : hell).")
st.caption(("Das 8×8 ist vorgerechnet. " if e5 in C.E5_FROZEN else "")
           + "Standardregel, Felder spaltenweise nummeriert. Prüf-Feldbesuche sind eine eigene Einheit (beim Fluten aufgenommene Felder) und werden nicht mit Knoten "
             "verrechnet. Gemessen sind nur diese beiden Prüfungen; ob andere Zusätze helfen, bleibt offen.")

st.markdown("---")

# --- Experiment 6: wo die LP nicht reicht -----------------------------------------------------------------------------

st.subheader("🔬 Experiment 6: Wo die LP nicht reicht")
st.markdown("Bei Brettern ist die LP genau dann zulässig, wenn es eine Pflasterung gibt, weil der Feldergraph **bipartit** "
            "ist (Satz). Ohne diese Struktur kann die LP zulässig sein, obwohl es keine Überdeckung gibt. Hier sind es "
            "Überdeckungen mit **Zweiermengen**, also perfekte Matchings in beliebigen Graphen.")
e6 = st.radio("Graph", list(C.GRAPHS), format_func=lambda k: C.GRAPHS[k]["label"], key="e6", horizontal=True)
graph = C.GRAPHS[e6]
result = graph_values(e6)
col_left, col_right = st.columns([2, 1])
with col_left:
    st.plotly_chart(V.build_graph(graph), width="stretch", key=f"e6_graph_{e6}", **PLOT)
with col_right:
    st.metric("Ecken (Items) / Kanten (Optionen)", f"{graph['vertices']} / {len(graph['edges'])}")
    st.metric("Überdeckungen", str(result["solutions"]))
    st.metric("Suche: Knoten", str(result["nodes"]))
    st.metric("LP-Relaxation", "zulässig" if result["lp"] else "unzulässig")
st.caption("An den Kanten steht eine von Hand gerechnete Lösung der LP: an jeder Ecke ist die Summe genau 1."
           + (" Ohne die Ecke 0 zerfällt der Graph in drei Teile mit je drei Ecken; die Mitte kann nur einen davon "
              "versorgen (Satz von Tutte)." if e6 == "drei_mitte" else ""))
show(verdict_graph(graph["vertices"], result["solutions"], result["lp"], result["vertex"], result["nodes"]))
st.caption("Unter allen zusammenhängenden Graphen mit 4 und mit 6 Ecken gibt es keinen, bei dem die LP zulässig ist, aber "
           "keine Überdeckung existiert (im Test aufgezählt); mit 8 Ecken ist nicht gezählt.")

st.markdown("---")

# --- Grenzen ----------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    f"""
| Annahme oder Grenze | Was daraus folgt | Wer setzt an |
|---|---|---|
| Nur die **Standard-Kodierung**: Items sind die Felder, Optionen die Dominos | mit zusätzlichen Items, Vorverarbeitung oder weiteren Prüfungen kann die Suche anders aussehen; gemessen sind Merken, Parität und Farbe je Gebiet | Experiment 5 |
| **Eine Summe über viele Felder** ist hier kein einzelnes Item | ein Item verlangt „genau eine“ oder „höchstens eine“ Option, die Farbbilanz ist eine Summe (Argument, nicht gemessen; über Hilfskonstruktionen mit mehreren Items sagt es nichts); ob Vielfachheiten sie sehen, ist hier nicht gemessen | [Vielfachheiten]({REPO}ueberdeckung-vielfachheiten-demo) |
| **Kleiner CDCL-Löser** ohne Abstimmung, ein Kodierungsverfahren | über andere Löser, andere Kodierungen oder stärkere Schlussweisen sagt das nichts | [Beweise prüfen]({REPO}beweise-pruefen-demo) |
| Die LP entscheidet nur dank **bipartitem** Feldergraphen | auf anderen Graphen kann die LP zulässig sein, ohne dass es eine Überdeckung gibt | Experiment 6; zur Ganzzahligkeit bei Kosten [Kosten]({REPO}gewichtete-ueberdeckung-demo) |
| **Zufällige Löcher** zeigen eine Verteilung | in den gemessenen Reihen sind die unlösbaren meist billig; über andere Verteilungen sagt das nichts | Experiment 4 |
| **Knoten, Zustände, Konflikte sind keine Laufzeit** | wie teuer ein Schritt ist, hängt an Datenstruktur, Sprache und Rechner | [Algorithmus X und Dancing Links]({REPO}algorithmus-x-demo) |
| **Symmetrie** wird nicht genutzt | gespiegelte Teilaufgaben werden neu durchsucht | [Symmetrie brechen]({REPO}symmetrie-brechen-demo) (an anderen Aufgaben) |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/verstuemmeltes-schachbrett-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Brett aus Feldern mit seinen möglichen Dominolagen; gesucht ist eine Auswahl von Lagen, die jedes Feld genau einmal deckt, oder ein Beweis, dass es keine gibt. Als Matrix mit Einsen und Nullen sind die Felder die Zeilen und die Lagen die Spalten.

| Symbol | Bedeutung |
|---|---|
| $A$, $a_o$ | Matrix mit Einsen und Nullen und ihre Spalte zur Lage $o$; jede Spalte hat zwei Einsen |
| $x_o$, $m$ | Wahl der Lage $o$ (in der Relaxation anteilig); Zahl der Lagen |
| $S$, $N(S)$ | Menge von Feldern einer Farbe und alle ihre Nachbarfelder |
| $y_v$ | Gewicht des Feldes $v$ |
| $\mathbf 1$ | Vektor aus lauter Einsen |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/verstuemmeltes-schachbrett-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Modell.** Gegeben ein Brett mit Feldern $v$ und Dominolagen $o = 1, \dots, m$; gesucht eine Auswahl von Lagen, die
jedes Feld genau einmal deckt. Als 0/1-Matrix (OR-Schreibweise: Felder sind Zeilen, Lagen Spalten):

| Symbol | Bedeutung |
|---|---|
| $A$ | 0/1-Matrix, $a_{vo} = 1$, wenn die Lage $o$ das Feld $v$ deckt; jede Spalte hat zwei Einsen |
| $a_o$ | Spalte der Lage $o$ |
| $x_o$ | 1, wenn die Lage $o$ gewählt ist |
| $S, N(S)$ | Menge von Feldern einer Farbe und alle ihre Nachbarfelder |
| $y_v$ | Gewicht eines Feldes |
| $\mathbf 1$ | Vektor aus lauter Einsen |

**Modell** (vollständig; die Suche selbst beschreibt die Demo zu Algorithmus X):
"""
    )
    st.markdown(r"$$A x = \mathbf 1, \qquad x \in \{0, 1\}^m$$")
    st.markdown("**LP-Relaxation:**")
    st.markdown(r"$$A x = \mathbf 1, \qquad x \ge 0$$")
    st.markdown(r"**Hall-Zertifikat.** Gilt $\left|N(S)\right| < \left|S\right|$, dann setze")
    st.markdown(r"$$y_v = \begin{cases} +1 & v \in S \\ -1 & v \in N(S) \\ 0 & \text{sonst} \end{cases}$$")
    st.markdown(
        r"Jede Lage verbindet zwei Felder verschiedener Farbe. Liegt eines in $S$, liegt das andere in $N(S)$ (Summe 0); "
        r"sonst ist die Summe höchstens 0. Also"
    )
    st.markdown(r"$$y^{\top} a_o \le 0 \quad \text{für jede Lage } o, \qquad y^{\top} \mathbf 1 = \left|S\right| - \left|N(S)\right| > 0$$")
    st.markdown(r"Gäbe es $x \ge 0$ mit $A x = \mathbf 1$, so wäre")
    st.markdown(r"$$0 < y^{\top} \mathbf 1 = y^{\top} A x \le 0$$")
    st.markdown(
        r"""
ein Widerspruch: schon die LP ist unzulässig. **Farbargument:** $y = +1$ auf der häufigeren Farbe, $-1$ auf der anderen.
Dann hat jede Lage die Summe 0:
"""
    )
    st.markdown(r"$$y^{\top} A = 0, \qquad y^{\top} \mathbf 1 = \text{Differenz der Farbzahlen}$$")
    st.markdown(
        r"""
Umgekehrt ist die LP eines **bipartiten** Graphen genau dann zulässig, wenn es ein perfektes Matching gibt: die
Inzidenzmatrix ist dort total unimodular, jede Ecke ganzzahlig (Lehrbuchsatz). Auf nicht bipartiten Graphen gilt das nicht
(Experiment 6).

**Untere Schranke.** Für Resolution ist die Größe jedes Widerlegungsbeweises für das $2n \times 2n$-Brett ohne zwei
gegenüberliegende Ecken $2^{\Omega(n)}$ (Dantchev und Riis, FOCS 2001; hier nach Dantchevs Dissertation, BRICS DS-02-2,
2002, Satz 2.1). Laut Dantchev hat Alekhnovich unabhängig die schwächere Fassung mit $\sqrt n$ im Exponenten bewiesen
(dessen Aufsatz nicht gelesen).

**Literatur.** D. E. Knuth, „Dancing Links“, 2000, [arXiv:cs/0011047](https://arxiv.org/abs/cs/0011047). S. Dantchev,
Dissertation, [BRICS DS-02-2](https://www.brics.dk/DS/02/2/BRICS-DS-02-2.pdf), 2002. M. Heule, B. Kiesl, A. Biere,
„Clausal Proofs of Mutilated Chessboards“.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html)."
)

sync_query_params({key: st.session_state[key] for key in SETTING_SPECS})
