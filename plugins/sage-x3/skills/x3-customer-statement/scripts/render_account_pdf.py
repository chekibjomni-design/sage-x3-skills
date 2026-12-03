#!/usr/bin/env python3
"""Render a general-ledger extract or a customer statement as a clean PDF.

Usage from Python:

    from render_account_pdf import render_account_pdf
    render_account_pdf(
        "grand_livre_411000.pdf",
        title="Grand livre — compte 411000",
        meta=["Société : DEMO", "Période : 01/01/2026 – 31/03/2026"],
        opening_balance=1250.0,
        rows=[{"date": date(2026, 1, 5), "journal": "VEN", "piece": "FAC-0001",
               "label": "Facture client", "debit": 500.0, "credit": 0.0}],
        decimals=3,
    )

Rows need: date, piece, label, debit, credit. Optional: journal, due_date, lettrage.
Amounts are positive; the running balance is computed here (debit − credit).
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

NAVY = colors.HexColor("#0b1f33")
LIGHT = colors.HexColor("#eef3f8")


def fmt_amount(value, decimals: int = 2) -> str:
    """French format: thousands separated by a space, comma decimals, blank for zero."""
    if value in (None, 0, 0.0):
        return ""
    q = Decimal(str(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    sign = "-" if q < 0 else ""
    whole, _, frac = f"{abs(q):.{decimals}f}".partition(".")
    groups = []
    while whole:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    text = " ".join(groups)
    return f"{sign}{text},{frac}" if decimals else f"{sign}{text}"


def fmt_date(value) -> str:
    if isinstance(value, (date, datetime)):
        if value.year <= 1753:          # Sage X3 empty date
            return ""
        return value.strftime("%d/%m/%Y")
    return str(value or "")


class _NumberedCanvas(canvas.Canvas):
    """Adds 'Page x / y' and a footer line on every page."""

    def __init__(self, *args, footer: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self._saved = []
        self._footer = footer

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved)
        for state in self._saved:
            self.__dict__.update(state)
            w, _ = self._pagesize
            self.setFont("Helvetica", 8)
            self.setFillColor(colors.grey)
            self.drawString(15 * mm, 8 * mm, self._footer)
            self.drawRightString(w - 15 * mm, 8 * mm, f"Page {self._pageNumber} / {total}")
            super().showPage()
        super().save()


def render_account_pdf(path: str, *, title: str, meta: list[str], rows: list[dict],
                       opening_balance: float = 0.0, decimals: int = 2,
                       show_due_date: bool = False, footer: str = "") -> dict:
    """Write the PDF and return the totals so the caller can check them."""
    styles = getSampleStyleSheet()
    h = ParagraphStyle("h", parent=styles["Title"], textColor=NAVY, fontSize=15, alignment=0)
    small = ParagraphStyle("s", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#333333"))
    cell = ParagraphStyle("c", parent=styles["Normal"], fontSize=8, leading=10)

    header = ["Date", "Journal", "Pièce", "Libellé"]
    if show_due_date:
        header.append("Échéance")
    header += ["Débit", "Crédit", "Solde"]

    data = [header]
    open_row = ["", "", "", Paragraph("<b>Solde d'ouverture</b>", cell)]
    if show_due_date:
        open_row.append("")
    open_row += ["", "", fmt_amount(opening_balance, decimals) or "0"]
    data.append(open_row)

    balance = Decimal(str(opening_balance))
    tot_d = tot_c = Decimal(0)
    for r in rows:
        d = Decimal(str(r.get("debit") or 0))
        c = Decimal(str(r.get("credit") or 0))
        tot_d += d
        tot_c += c
        balance += d - c
        line = [fmt_date(r.get("date")), r.get("journal", ""), r.get("piece", ""),
                Paragraph(str(r.get("label", "")), cell)]
        if show_due_date:
            line.append(fmt_date(r.get("due_date")))
        line += [fmt_amount(d, decimals), fmt_amount(c, decimals), fmt_amount(balance, decimals) or "0"]
        data.append(line)

    total_row = ["", "", "", Paragraph("<b>Totaux de la période</b>", cell)]
    if show_due_date:
        total_row.append("")
    total_row += [fmt_amount(tot_d, decimals), fmt_amount(tot_c, decimals), fmt_amount(balance, decimals) or "0"]
    data.append(total_row)

    widths = [22 * mm, 16 * mm, 30 * mm, None]
    if show_due_date:
        widths.append(22 * mm)
    widths += [28 * mm, 28 * mm, 30 * mm]
    page = landscape(A4)
    fixed = sum(w for w in widths if w)
    widths = [w or (page[0] - 30 * mm - fixed) for w in widths]

    table = LongTable(data, colWidths=widths, repeatRows=1)
    n = len(header)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (n - 3, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 2), (-1, -2), [colors.white, LIGHT]),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#dde7f0")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#dde7f0")),
        ("FONTNAME", (n - 3, -1), (-1, -1), "Helvetica-Bold"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#c8d3de")),
    ]))

    story = [Paragraph(title, h)] + [Paragraph(m, small) for m in meta] + [Spacer(1, 6 * mm), table]
    doc = SimpleDocTemplate(path, pagesize=page, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=15 * mm, bottomMargin=15 * mm, title=title)
    doc.build(story, canvasmaker=lambda *a, **k: _NumberedCanvas(*a, footer=footer, **k))
    return {"debit": float(tot_d), "credit": float(tot_c), "closing_balance": float(balance)}


if __name__ == "__main__":   # quick demo with fictitious data
    from datetime import timedelta
    demo = [{"date": date(2026, 1, 1) + timedelta(days=3 * i), "journal": "VEN" if i % 3 else "BQ",
             "piece": f"PIECE-{i:04d}", "label": "Facture client" if i % 3 else "Règlement virement",
             "debit": 0 if i % 3 == 0 else 1234.5 + i, "credit": 2000 if i % 3 == 0 else 0}
            for i in range(60)]
    print(render_account_pdf("demo_grand_livre.pdf", title="Grand livre — compte 411000 (démo)",
                             meta=["Société : DEMO", "Période : 01/01/2026 – 31/03/2026"],
                             rows=demo, opening_balance=5000, decimals=3, footer="Données fictives"))
