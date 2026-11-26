"""PDF-Bericht zum Ergebnis oben (fpdf2, Kernschrift Helvetica): Brett, Verdikt, Kennzahlen. Wird erst auf Klick erzeugt."""

from __future__ import annotations

from fpdf import FPDF

# Zeichen außerhalb von Latin-1, die die Kernschriften nicht können
REPLACEMENTS = {"„": '"', "“": '"', "”": '"', "–": "-", "—": "-", "−": "-", "…": "...", "→": "->", "≤": "<=", "ᵀ": "^T",
                "€": "EUR"}


def latin1(text: str) -> str:
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_pdf(title: str, board: str, verdict: str, rows: list[tuple[str, str]], note: str) -> bytes:
    """`rows`: (Kennzahl, Wert); `note`: Voraussetzungen der Zahlen."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.multi_cell(0, 8, latin1(title), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1(f"Brett: {board}"), new_x="LMARGIN", new_y="NEXT")
    pdf.multi_cell(0, 6, latin1(verdict.replace("**", "")), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(110, 6, "Kennzahl", border=1)
    pdf.cell(60, 6, "Wert", border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 10)
    for name, value in rows:
        pdf.cell(110, 6, latin1(name), border=1)
        pdf.cell(60, 6, latin1(value), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(0, 5, latin1(note), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
