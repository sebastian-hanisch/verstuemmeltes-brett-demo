# Was die Suche nicht sieht: das verstümmelte Schachbrett – Streamlit-Demo

<!-- TODO nach dem Deploy: direkt hierher den Live-Link setzen (Leerzeile davor und danach):
**[→ Demo live ausprobieren](https://sebastianhanisch-verstuemmeltes-brett-demo.streamlit.app/)** -->

Konzept-Demo der Reihe „Exakte Überdeckung und Dancing Links“ für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Sie ist der Kontrast zur [ueberdeckung-merken-demo](https://github.com/sebastian-hanisch/ueberdeckung-merken-demo): Merken spart dort Arbeit, die sonst doppelt anfällt. Hier senkt Merken die Knotenzahl ebenfalls deutlich, die Zahl der gemerkten Zustände wächst aber bis zur größten gemessenen Brettgröße (14×14) weiter. Die Auflösung ist ein anderes Argument, das Algorithmus X selbst nicht hat.

Die Aufgabe: Einem n×n-Schachbrett fehlen zwei **gegenüberliegende Ecken**. Lässt es sich mit **Dominosteinen** pflastern, jedes Feld genau einmal? Nein: beide Ecken haben dieselbe Farbe, es bleiben ungleich viele Felder je Farbe, und jeder Stein deckt eines von jeder.

## Warum dieses Problem

**Kernfrage:** Was sieht eine Zählung, was die Suche nicht sieht, und was hilft?

**Kurz gesagt:** Beim 8×8-Brett ohne zwei gegenüberliegende Ecken setzt Algorithmus X (Standardregel, Felder spaltenweise nummeriert) **959 561 Steine**, bevor er „unlösbar“ weiß; über 100 zufällige Nummerierungen sind es 139 485 bis 898 907. Eine Zählung genügt: 30 Felder der einen, 32 der anderen Farbe, und derselbe Schluss als Gewicht ±1 je Feld beweist, dass schon die LP unzulässig ist. Merken senkt die Suche auf 1 494 Knoten bei 1 158 gemerkten Zuständen, wächst aber bis 14×14 weiter. Nicht jede Unlösbarkeit ist so: Zufällig durchlöcherte unlösbare Bretter erledigt die Suche in den gemessenen Reihen meist sofort oder in wenigen Knoten.

## Modell

* **Items** und **Optionen** (so nennt es Knuth; OR-Texte führen Items als Zeilen und Optionen als Spalten einer 0/1-Matrix): jedes Feld ist ein primäres Item (genau einmal), jede Dominolage eine Option mit zwei Items.
* Felder **spaltenweise** nummeriert, je Feld erst die Lage nach unten, dann die nach rechts.
* **Algorithmus X mit der Standardregel:** das offene Item mit der kürzesten Liste, bei Gleichstand die kleinste Nummer, Optionen in Nummernfolge, eine leere Liste beendet den Zweig.
* **Vier Zähleinheiten, nie gegeneinander gerechnet:** **Knoten** = gesetzte Optionen ohne die Wurzel; **gemerkte Zustände** (Mengen belegter Felder im Merkspeicher, die Wurzel eingeschlossen); **Konflikte** des CDCL-Lösers; **Prüf-Feldbesuche** der Gebietsprüfung. Die LP meldet nur zulässig oder unzulässig.
* **Hall-Bedingung:** Eine Pflasterung ist ein perfektes Matching im Feldergraphen, und der ist bipartit (die beiden Farben). Gibt es eine Menge S einer Farbe mit weniger Nachbarfeldern N(S) als Feldern, gibt es keine Pflasterung. Die Formeln und der Beweis in zwei Zeilen stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Verfahren | Was es tut | Rechnung |
|---|---|---|
| Algorithmus X | die Suche oben | live bis 6×6, 8×8 und der Abbruch beim 10×10 vorgerechnet |
| Merken | dieselbe Suche, die je Menge belegter Felder die Zahl der Pflasterungen darunter merkt | live bis 12×12, 14×14 vorgerechnet |
| CDCL-Löser | Lernen, VSIDS, Phasenspeicher, Neustarts nach der Luby-Folge (Einheit 32), zwei beobachtete Literale, kein Löschen, keine Vorverarbeitung; direkte Kodierung (je Feld „mindestens ein Stein“ und je zwei Lagen eines Feldes „nicht beide“); 5 Löser-Seeds mit Rauschen, keine Abstimmung | live bis 8×8, 10×10 vorgerechnet, 12×12 und 14×14 nicht gerechnet |
| LP-Relaxation | A x = 1, x ≥ 0 mit HiGHS (duales Simplex); gemeldet nur zulässig oder unzulässig | live |
| Matching und Hall-Menge | Kuhn-Matching; bei einem ungepaarten Feld alle über abwechselnde Wege erreichbaren Felder als S | live |
| Gebietsprüfung | nach jedem Stein und am Start die freien Felder fluten; **Parität** (gerade Feldzahl je Gebiet) oder **Farbe** (gleich viele Felder beider Farben je Gebiet) | 8×8 vorgerechnet, sonst live |
| kleinster Suchbaum | an jedem Zustand das beste Item, ohne Gedächtnis gezählt (Branch-and-Bound über die Mengen belegter Felder) | vorgerechnet (4×4, 4×6, 5×6) |

Der CDCL-Löser ist kein Wettbewerber, sondern zeigt, was Klausellernen in dieser Form hier tut. Über andere Löser (etwa Kissat oder CaDiCaL), andere Kodierungen oder stärkere Schlussweisen sagt er nichts.

**Vorgerechnete Werte** stehen in `vsb_messreihen.json` (Erzeuger `tools/vsb_make_tables.py` mit `--check`, alle Teile zusammen etwa 6 bis 7 Minuten) und sind in der App so gekennzeichnet. Alles sind ganzzahlige Zählungen, keine Zeiten.

## Befunde (gemessen, keine Behauptungen)

### Die Brettreihe: verstümmelte n×n-Bretter

| n | Farben | Suche: Knoten (spaltenweise) | mit Merken: Knoten / Zustände | CDCL: Konflikte Median (kleinster bis größter) | LP |
|---|---|---|---|---|---|
| 4 | 6 / 8 | 10 | 10 / 11 | 4 (2 bis 4) | unzulässig |
| 6 | 16 / 18 | 944 | 169 / 143 | 45 (33 bis 56) | unzulässig |
| 8 | 30 / 32 | 959 561 | 1 494 / 1 158 | 774 (513 bis 1 006) | unzulässig |
| 10 | 48 / 50 | über 20 000 000 (Abbruch) | 10 000 / 7 442 | 6 462 (6 019 bis 8 892) | unzulässig |
| 12 | 70 / 72 | nicht gerechnet | 58 590 / 42 661 | nicht gerechnet | unzulässig |
| 14 | 96 / 98 | nicht gerechnet | 318 114 / 228 790 | nicht gerechnet | unzulässig |

* Standardregel, Felder spaltenweise; 5 Löser-Seeds (0 bis 4). Tests: `test_claims.py` (4 bis 12 live, die CDCL-Läufe bis 8 live; die übrigen Werte sind eingefroren und werden mit `--check` neu gerechnet).
* Beim 10×10 hat die abgebrochene Suche bis dahin höchstens 48 Steine gelegt. Der Abbruch heißt „nicht entschieden“, die Unlösbarkeit folgt aus der Farbzählung.
* Unter keinem gemerkten Zustand liegt hier eine Pflasterung (alle zählen 0).
* Mit Merken wächst die Knotenzahl je Schritt n → n+2 ab n = 6 um das 8,8-, 6,7-, 5,9- und 5,4-Fache. Das ist bis 14×14 gemessen; ein Wachstumsgesetz wird daraus nicht abgeleitet.

### Nummerierung und Item-Wahl

Die Nummern der Felder entscheiden bei gleich langen Listen. Je 100 zufällige Nummerierungen (SplitMix64, Zufalls-Seeds 0 bis 99):

| Brett | spaltenweise | zufällig: kleinste / Median / größte | darunter / darüber |
|---|---|---|---|
| 4×4 | 10 | 10 / 10 / 10 | alle gleich |
| 6×6 | 944 | 267 / 595 / 1 098 | 93 / 7 |
| 8×8 | 959 561 | 139 485 / 417 501 / 898 907 | 100 / 0 |

* **Die Zahl 959 561 gehört zur spaltenweisen Nummerierung.** Beim 8×8 lagen alle 100 zufälligen darunter; beim 6×6 liegen 7 darüber.
* **Ohne Rücksicht auf die Listenlänge** (6×6, in jedem Zustand ein zufälliges offenes Feld, 20 Zufalls-Seeds 0 bis 19): 82 039 bis 117 583 Knoten, Median 101 716, also das rund 87- bis 125-Fache der 944.
* **Wann ist die tiefste Teilpflasterung erreicht?** Spaltenweise legt schon der erste Abstieg, ohne einen Stein zurückzunehmen, so viele Steine wie die ganze Suche überhaupt (4×4: 6, 6×6: 16, 8×8: 30, immer einen weniger als nötig; Zustände 7, 17, 31). Bei zufälliger Nummerierung gilt das beim 8×8 nur in 25 von 100 Fällen; die erste tiefste Teilpflasterung kommt dort spätestens im Zustand 15 738. Beim 4×4 erreichen 36 von 100 Nummerierungen nur 5 Steine, beim 6×6 zwei von 100 nur 15.
* **30 Steine beim 8×8:** spaltenweise liegen in **13 922 Zuständen** der Suche 30 Steine. Knuth (2000) schreibt, dass seine Suche (DLX) bei diesem Brett 13 922 Wege findet, 30 der 31 Dominos zu legen; so viele Zustände mit 30 Steinen zählt auch diese Suche. Das ist nicht die Zahl aller Möglichkeiten, 30 Dominos zu legen; davon gibt es weit mehr. Seine Reihenfolge der Spaltenköpfe ist hier nicht nachgeprüft, seine Updates werden nicht gezählt; bei zufälliger Nummerierung sind es 568 bis 51 774 Zustände.

**Kleinstmöglicher Suchbaum** (an jedem Zustand das beste Item, ohne Gedächtnis gezählt):

| Brett ohne zwei Felder einer Farbe | Standardregel | bestes Item an jedem Zustand | mit Merken: Knoten / Zustände |
|---|---|---|---|
| 4×4 | 10 | 10 | 10 / 11 |
| 4×6 | 61 | 27 | 34 / 31 |
| 5×6 | 234 | 35 | 80 / 67 |

Auf diesen kleinen Brettern ist die Standardregel zum Teil weit vom Besten entfernt (5×6: 234 gegen 35). Wie der kleinste Baum mit der Brettgröße wächst, ist nicht gemessen (nur drei Werte). Bei den Brettern der Breite 4 (4×6, 4×8, 4×10, 4×12) braucht die Standardregel 61, 284, 1 263 und 5 561 Knoten (je zwei Spalten mehr etwa das 4,4- bis 4,7-Fache), mit Merken 34, 56, 78 und 100 (je 22 mehr). Bei den Rechtecken fehlt immer das Feld oben links, dazu das unten rechts bzw. bei ungerader Seitensumme das Feld links daneben.

### Ein Beweis in ±1

* **Farbargument:** y = +1 auf der häufigeren Farbe, −1 auf der anderen. Jede Dominolage hat die Summe 0, die Summe aller y ist die Differenz der Farbzahlen. Am verstümmelten Brett ist sie 2, also hat schon A x = 1, x ≥ 0 keine Lösung.
* **Hall-Menge:** Das Matching liefert eine Menge S mit |S| = |N(S)| + 1: beim verstümmelten Brett 7 gegen 6, 17 gegen 16, 31 gegen 30 (n = 4, 6, 8; bei n = 10, 12, 14 ebenso mit 49/48, 71/70, 97/96). y = +1 auf S, −1 auf N(S) hat je Lage eine Summe 0 oder −1 und die Gesamtsumme 1.
* Beide Prüfungen sind rein ganzzahlig (`test_graph.py`); die LP meldet auf allen sechs Brettern „unzulässig“. Auf bipartiten Graphen ist die LP genau dann zulässig, wenn es eine Pflasterung gibt, und jede Ecke ist ganzzahlig (Lehrbuchsatz; auf 150 Zufallsbrettern gegen die Aufzählung aller Teilmengen geprüft, `test_oracle_verstuemmeltes_brett.py`).

### Zwei Bretter mit Flur: ausgeglichene Farben, trotzdem unlösbar

Links ein n×n-Brett ohne zwei Ecken der einen Farbe, rechts eines ohne zwei der anderen, dazwischen zwei leere Spalten, verbunden durch zwei Flurfelder in Zeile n/2 (ab 0 gezählt). Aus jedem Brett kann höchstens ein Stein in den Flur.

| n | Felder / Lagen | Farben | größtes Matching | S / N(S) | LP | Standardregel | feste Item-Folge | Merken: Knoten / Zustände | CDCL Konflikte Median (kleinster bis größter) |
|---|---|---|---|---|---|---|---|---|---|
| 4 | 30 / 43 | 15 / 15 | 14 von 15 | 7 / 6 | unzulässig | 12 | 33 | 12 / 13 | 3 (2 bis 4) |
| 6 | 70 / 115 | 35 / 35 | 33 von 35 | 17 / 16 | unzulässig | 944 | 5 349 | 169 / 143 | 46 (36 bis 71) |
| 8 | 126 / 219 | 63 / 63 | 62 von 63 | 31 / 30 | unzulässig | 1 364 771 | über 3 000 000 (Abbruch) | 1 502 / 1 128 | 698 (572 bis 929) |

* Das **Farbargument sagt hier nichts**, Matching, Hall-Menge und LP schon.
* Dieselbe Form lösbar (je Brett fehlt eine Ecke jeder Farbe): die erste Lösung steht bei beiden Regeln nach 15, 35 und 63 Knoten, also ohne einen Rückschritt; mit Merken gezählt sind es 144, 2 637 376 und 5 935 577 180 416 Pflasterungen.
* Ohne Flur (zwei getrennte Teile) braucht die Standardregel 10 (n = 4) und 944 (n = 6) Knoten, genau so viele wie das verstümmelte Brett gleicher Größe, das im linken Teil steckt. Dass die Suche dort nur den linken Teil widerlegt, ist eine Deutung; der Baum ist nicht ausgewertet.

### Unlösbar ist nicht gleich schwer

Je Reihe 500 Bretter n×n, von jeder Farbe k zufällige Felder entfernt (die Farben sind also immer ausgeglichen), Zufalls-Seed 2610 + n + k, Suche bis zur ersten Lösung bzw. bis zum Beweis (Standardregel), Budget 300 000 Knoten, kein Abbruch. Lösbar oder nicht entscheidet unabhängig davon das Matching.

| n, k | unlösbar | davon mit Feld ohne Nachbarn (0 Knoten) | übrige unlösbare: Median / größter | lösbare, erste Lösung: Median / größter |
|---|---|---|---|---|
| 6, 2 | 11 | 11 | keine | 16 / 23 |
| 6, 4 | 182 | 93 | 4 / 12 | 14 / 19 |
| 8, 2 | 4 | 4 | keine | 30 / 33 |
| 8, 4 | 53 | 28 | 3 / 724 | 28 / 128 |
| 8, 8 | 370 | 184 | 6 / 323 | 24 / 63 |

* Beim 8×8 mit k = 8 sind 370 von 500 farblich ausgeglichenen Brettern unlösbar, und die Suche merkt es in dieser Reihe mit höchstens 323 Knoten (über alle fünf Reihen höchstens 724). Das verstümmelte 8×8 braucht spaltenweise nummeriert 959 561 Knoten.
* In dieser Tabelle ist „Median“ bei gerader Anzahl der obere der beiden mittleren Werte.
* **Lösbar finden und unlösbar beweisen sind verschiedene Aufgaben**: Die lösbaren Bretter suchen nur eine Lösung, die unlösbaren müssen alles ausschließen.
* Diese Reihen zeigen, dass **unlösbar allein nicht schwer** heißt. Dass es keine anderen schweren Bretter gibt, zeigen sie nicht.

### Lösbare Bretter zum Vergleich

Zwei **Ecken verschiedener Farbe** fehlen (oben links und oben rechts): die erste Lösung steht bei beiden Regeln nach 7, 17, 31 und 49 Knoten (n = 4, 6, 8, 10), das sind so viele wie Steine. Mit Merken gezählt sind es 12, 1 624, 2 436 304 und 39 584 562 336 Pflasterungen mit 26, 240, 1 717 und 10 666 Knoten; ohne Merken ist nur bis 6×6 alles gezählt (47 und 6 445 Knoten). Die 2 436 304 nennt auch die [kasteleyn-demo](https://github.com/sebastian-hanisch/kasteleyn-demo) (dort mit einer Determinante).

### Eine Zusatzidee in der Suche: Gebietsprüfung

| Brett (Felder spaltenweise nummeriert) | ohne | Parität: Knoten (Feldbesuche) | Farbe je Gebiet: Knoten (Feldbesuche) |
|---|---|---|---|
| verstümmelt 4×4 | 10 | 10 (90) | 0 am Start (14) |
| verstümmelt 6×6 | 944 | 941 (10 349) | 0 am Start (34) |
| verstümmelt 8×8 | 959 561 | 947 708 (11 635 162) | 0 am Start (62) |
| zwei Bretter n = 4 | 12 | 10 (234) | 10 (234) |
| zwei Bretter n = 6 | 944 | 941 (39 329) | 717 (30 190) |
| lösbar 6×6, alle 1 624 Lösungen | 6 445 | 6 445 (28 268) | 6 445 (28 268) |

* Beide Bedingungen sind notwendig; die Lösungszahl bleibt in allen Fällen gleich (auch auf 150 kleinen Zufallsbrettern gegen die Aufzählung).
* Am verstümmelten Brett **ist** die Farbprüfung am Start das Farbargument: Sie hilft der Suche nicht, sie ersetzt sie. Beim Flur-Brett ist der Start ausgeglichen; dort bleiben der Suche 10 von 12 Knoten (n = 4) und 717 von 944 (n = 6, 24,0 % weniger).
* Parität spart beim 8×8 nur 1,2 % der Knoten und nimmt dafür 11 635 162 Felder in ihre Gebiete auf (eine eigene Einheit, nicht mit Knoten verrechnet).
* Gemessen sind nur diese beiden Prüfungen; ob mehr Mathematik im Modell hilft, wird nicht allgemein behauptet.

### Wo die LP nicht reicht

Ohne bipartite Struktur kann die LP zulässig sein, obwohl es keine Überdeckung gibt (Überdeckung mit Zweiermengen = perfektes Matching in einem beliebigen Graphen):

| Graph | Ecken | Überdeckungen | LP | Suche: Knoten |
|---|---|---|---|---|
| ein Dreieck | 3 | 0 | zulässig (alle 1/2) | 2 |
| zwei Dreiecke ohne Brücke | 6 | 0 | zulässig (alle 1/2) | 2 |
| zwei Dreiecke mit Brücke | 6 | 1 | zulässig | 4 |
| drei Dreiecke an einer Mitte | 10 | 0 | zulässig (z. B. Mitte je 1/3, im Dreieck 1/3, 1/3, 2/3) | 5 |

* Bei den drei Dreiecken an einer Mitte gibt es keine Überdeckung, weil ohne die Mitte drei Teile mit ungerader Eckenzahl bleiben und die Mitte nur einen bedienen kann (Satz von Tutte). Die Suche braucht hier 5 Knoten: **eine Lücke der LP heißt nicht, dass die Suche schwer ist.**
* Die App zeigt an den Kanten eine von Hand gerechnete LP-Lösung; welche Ecke HiGHS liefert, kann von der Version abhängen, geprüft wird nur ihre Klasse bei den Fällen ohne ganze Lösung (dort ist jede Ecke halbzahlig).
* Unter allen zusammenhängenden Graphen mit 4 und mit 6 Ecken (38 bzw. 26 704 beschriftete Graphen) gibt es keinen, bei dem die LP zulässig ist, aber keine Überdeckung existiert (geprüft ohne LP über den bipartiten Doppelgraphen, `test_oracle_verstuemmeltes_brett.py`). Graphen mit 8 Ecken sind nicht aufgezählt.

### Was in der Literatur bewiesen ist (nicht hier gemessen)

Für Resolution, die Grundlage heutiger SAT-Löser ohne stärkere Schlussweisen, ist ein exponentieller Aufwand bewiesen (2^Ω(n), Dantchev und Riis). Gemeint ist das 2n×2n-Brett ohne zwei gegenüberliegende Ecken; zitiert nach Dantchevs Dissertation (BRICS DS-02-2, 2002, Satz 2.1). Dort heißt es auch, Alekhnovich habe unabhängig die schwächere Fassung mit √n im Exponenten bewiesen (dessen Aufsatz ist nicht gelesen). Heule, Kiesl und Biere („Clausal Proofs of Mutilated Chessboards“) berichten, dass heutige SAT-Löser an großen Brettern dieser Familie scheitern (exponentielle Laufzeit), stärkere Beweissysteme aber kurze Beweise haben. Eine Aussage über **jede** Item-Wahl von Algorithmus X wird hier nicht getroffen, und die gemessenen Zahlen belegen keine Wachstumsrate.

## Ehrliche Grenzen

* Alle Zahlen gelten für diese Bretter, diese Kodierung, diese Nummerierung und diese Wahlregel. „Schwer“ meint die Familie der verstümmelten Bretter (samt Flur-Brettern daraus) für die Suche hier; auf Zufallsbrettern ist nur Algorithmus X gemessen, Merken und CDCL nicht. Als Matching-Aufgabe ist dieselbe Familie leicht.
* Der CDCL-Löser ist klein, in reinem Python geschrieben und nicht abgestimmt; die Konfliktzahlen hängen an seiner Fassung und an den Löser-Seeds.
* Die Farbbilanz lässt sich in reiner exakter Überdeckung nicht als einzelnes Item ausdrücken (ein Item verlangt genau eine oder höchstens eine Option, die Bilanz ist eine Summe). Das ist ein Argument, keine Messung; über Hilfskonstruktionen mit mehreren Items sagt es nichts, und ob Vielfachheiten sie sehen, ist hier nicht gemessen.
* Der kleinste Suchbaum ist nur für drei kleine Bretter berechnet.
* Zufällige Löcher sind **eine** Art, unlösbare Bretter zu erzeugen; über andere Verteilungen sagt sie nichts.
* Knoten, Zustände, Konflikte und Feldbesuche sind keine Laufzeit. Es werden keine Zeiten verglichen.

## Befunde und Korrekturen gegenüber früheren Rechnungen

Die früheren Rechnungen liegen nicht in diesem Repo: Ihre Werte und die genannte Übereinstimmung lassen sich hier nicht nachprüfen.

* **959 561 nur mit Nummerierung.** Eine frühere Rechnung mit anderem Zufallsmischen fand über 10 Nummerierungen 156 961 bis 599 641; hier sind es über 100 Nummerierungen 139 485 bis 898 907 (alle unter den 959 561 der spaltenweisen). Beim 6×6 liegen 7 von 100 sogar über den 944 der spaltenweisen.
* **Konfliktzahlen hängen am Löser.** Eine frühere Rechnung mit einer Vorgängerfassung des CDCL-Kerns nannte 2, 66, 729 und 10 362 Konflikte (n = 4 bis 10) und beim Flur-Brett 3, 57 und 741; mit dem hier kopierten Kern sind es 4, 45, 774 und 6 462 bzw. 3, 46 und 698. Suchknoten, gemerkte Zustände, Gebietsprüfung und Zufallslöcher stimmen mit der früheren Rechnung überein.
* **Der kleinste Baum entlastet die Wahlregel nicht.** Eine frühere Auswertung las aus 234 gegen 35 Knoten am 5×6, die Grenze liege nicht allein an der Wahlregel. Das folgt daraus nicht: Auf diesem Brett liegt viel an der Wahlregel. Ob sich das bei größeren Brettern fortsetzt, ist nicht gemessen.

## Verifikation

* **Handrechnung je Einheit** am 4×4 (10 Knoten, 2 Sackgassen; Wurzel wählt ein Feld mit Liste 2, die beiden Äste haben 6 und 4 Knoten) und am Flur-Brett n = 4 (`test_kern.py`, `test_graph.py`, `test_einheiten.py`, `test_board.py`).
* **Orakel** (`test_oracle_verstuemmeltes_brett.py`): Suche (beide Regeln), Merken, alle drei Fassungen der Gebietsprüfung, Matching, LP und Hall-Zeuge gegen die Aufzählung aller Teilmengen auf 150 zufälligen Teilbrettern des 4×4; Knotenzahlen gegen eine zweite Suche auf Python-Mengen; größtes Matching gegen networkx (Hopcroft-Karp) auf 80 Brettern; LP-Status auf nicht bipartiten Zufallsgraphen gegen den bipartiten Doppelgraphen.
* **Orakel für den CDCL-Kern** (`test_oracle_cdcl.py`): Antwort gegen Wahrheitstafel (120 Zufallsformeln) bzw. gegen die Aufzählung aller Teilmengen (kleine Bretter); jedes Modell geprüft; bei „unerfüllbar“ rechnet ein eigener, einfacher Prüfer jede gelernte Klausel per Einheitspropagation nach (RUP), bis zur leeren Klausel.
* **Kopien** (`test_kopien.py`): Kern, Aufgabenbauer und Zufallsgenerator aus der [algorithmus-x-demo](https://github.com/sebastian-hanisch/algorithmus-x-demo), der CDCL-Kern aus der [konfliktlernen-demo](https://github.com/sebastian-hanisch/konfliktlernen-demo) (Kern-Version 832b2c10dfdea62d); nach dem Modulkopf wörtlich gleich, übersprungen, wenn die Quelle fehlt.
* **Eigenschaften und Literaturwerte** (`test_eigenschaften_verstuemmeltes_brett.py`): Spiegeln, Transponieren und Umnummerieren, Prüfungen ändern keine Lösungszahl, jedes Zertifikat ist gültig; Dominozahlen 2, 36, 6 728 und 12 988 816 (OEIS A004003), 2 436 304, Knuths 13 922.
* **Claims** (`test_claims.py`): die Zahlen dieses README. Live nachgerechnet wird, was in Sekunden geht; nur mit `tools/vsb_make_tables.py --check` geprüft werden die Suche am 8×8 und 10×10, die 100 Nummerierungen am 8×8 (im Test Stichproben), 14×14 mit Merken, CDCL am 10×10, das Flur-Brett n = 8 in der Suche und die Gebietsprüfung am 8×8; außerdem die übrigen Nummerierungen am 6×6 und die übrigen Läufe der Zufallswahl (im Test Stichproben).
* **Oberfläche:** AppTest-Rauchtest, jede Auswahl jedes Experiments, jedes Preset mit seiner erwarteten Meldung, Layout, Presets, Verdikte, Randfälle, Laufzeit-Importe.

## Tests

227 Tests, Laufzeit seriell auf dem Entwicklungsrechner rund 90 Sekunden.

## Code-Struktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit sechs Experimenten |
| `vsb_core.py` | Algorithmus X auf Bitmasken (Kopie) |
| `vsb_instanzen.py` | Aufgabenbauer und Umstellen (Kopie) |
| `vsb_rng.py` | SplitMix64 (Kopie) |
| `vsb_cdcl.py` | CDCL-Löser (Kopie) |
| `vsb_board.py` | Bretter, Flur-Bretter, zufällige Löcher, Graphen |
| `vsb_search.py` | tiefste Teilpflasterung, zufällige Item-Wahl, Zählen mit Gedächtnis |
| `vsb_graph.py` | Matching, Hall-Menge, ganzzahlige Prüfung der Gewichte |
| `vsb_lp.py` | LP-Relaxation mit HiGHS |
| `vsb_region.py` | Gebietsprüfung in der Suche |
| `vsb_sat.py` | Kodierung des Bretts und die CDCL-Läufe |
| `vsb_holes.py` | zufällig durchlöcherte Bretter |
| `vsb_mintree.py` | kleinstmöglicher Suchbaum |
| `vsb_runs.py` | Läufe für App und Tabellen |
| `vsb_evaluation.py` | Verdikte als reine Funktionen, Zahlformate |
| `vsb_visualization.py` | Plotly-Abbildungen und Tabellen |
| `vsb_pdf_export.py` | PDF zum Ergebnis oben |
| `vsb_constants.py` | Bretter, Grenzen, Messeinstellungen, Presets |
| `vsb_presets.py` | Permalink, Presets, Zufalls-Seed |
| `vsb_layout.py` | fester Kopf |
| `vsb_messreihen.json` | vorgerechnete Zählungen |
| `tools/vsb_make_tables.py` | Erzeuger der Tabellen mit `--check` |
| `requirements.txt`, `requirements-dev.txt` | Laufzeit; dazu pytest und networkx |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

* CP-SAT oder ILP als weitere Verfahren: Die Frage ist, was die Suche sieht, nicht welches Verfahren gewinnt.
* Andere Kodierungen für den CDCL-Löser, Abstimmung, Vorverarbeitung, stärkere Beweissysteme; Läufe ab 12×12.
* Algorithmus M mit Vielfachheiten, um die Farbbilanz auszudrücken ([ueberdeckung-vielfachheiten-demo](https://github.com/sebastian-hanisch/ueberdeckung-vielfachheiten-demo)).
* Zählen von Pflasterungen mit Determinanten ([kasteleyn-demo](https://github.com/sebastian-hanisch/kasteleyn-demo)) und das Matching selbst ([hopcroft-karp-demo](https://github.com/sebastian-hanisch/hopcroft-karp-demo)).
* Merken mit fester Kantenreihenfolge und das Diagramm dahinter ([ueberdeckung-merken-demo](https://github.com/sebastian-hanisch/ueberdeckung-merken-demo), [frontier-diagramm-demo](https://github.com/sebastian-hanisch/frontier-diagramm-demo)).
* Symmetrie: Gespiegelte Teilaufgaben werden hier nicht zusammengelegt.

## Lokal ausführen

Entwickelt und getestet mit Python 3.14; die CI läuft mit Python 3.12.

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, pandas, SciPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zur Reihe: [Exakte Überdeckung: von der Suche zu den Kosten](https://sebastianhanisch.net/konzepte-exakte-ueberdeckung.html).
