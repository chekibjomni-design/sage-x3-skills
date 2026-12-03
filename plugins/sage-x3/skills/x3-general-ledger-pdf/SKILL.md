---
name: x3-general-ledger-pdf
description: Produce a general ledger (grand livre) extract for one or more accounts from Sage X3 as a clean, paginated PDF with opening balance, running balance and totals, ready to email or send through a messaging agent (WhatsApp, Teams). Use when the user asks for a grand livre, a ledger extract, an account history or "les mouvements du compte X" from Sage X3, especially as a PDF.
---

# General ledger (grand livre) PDF from Sage X3

Read `x3-data-model` first for the conventions (folder schema, `SNS_0` sign, one ledger).

## Inputs to ask for

- Folder (schema), ledger (`LED_0`) and, in multi-company folders, company (`CPY_0`)
- Account number, or an account prefix (e.g. `411` for all customer accounts)
- Period: start and end dates
- Number of decimals of the ledger currency (2 for EUR, 3 for TND…)

## 1. Opening balance

```sql
SELECT SUM(d.SNS_0 * d.AMTLED_0) AS opening_balance
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = ? AND d.ACC_0 = ? AND h.ACCDAT_0 < ?;     -- ? = start date
```

For income and expense accounts, the opening balance is zero at the start of a
fiscal year: restrict to `h.ACCDAT_0 >= <fiscal year start>`.

## 2. Movements of the period

```sql
SELECT h.ACCDAT_0                                   AS date,
       h.JOU_0                                      AS journal,
       d.NUM_0                                      AS piece,
       d.DES_0                                      AS label,      -- line description
       CASE WHEN d.SNS_0 = 1  THEN d.AMTLED_0 ELSE 0 END AS debit,
       CASE WHEN d.SNS_0 = -1 THEN d.AMTLED_0 ELSE 0 END AS credit,
       d.MTC_0                                      AS lettrage
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = ? AND d.ACC_0 = ? AND h.ACCDAT_0 BETWEEN ? AND ?
ORDER BY h.ACCDAT_0, d.NUM_0, d.LIN_0;
```

Check the label column first (`SELECT TOP 0 * FROM <FOLDER>.GACCENTRYD`): some
folders keep the useful text on the header or in a custom field.

## 3. Render the PDF

Use `scripts/render_account_pdf.py` (needs `pip install reportlab`):

```python
from render_account_pdf import render_account_pdf

totals = render_account_pdf(
    "grand_livre_411000_2026T1.pdf",
    title="Grand livre — compte 411000 Clients",
    meta=["Société : <company>", "Période : 01/01/2026 – 31/03/2026", "Ledger : <ledger>"],
    opening_balance=opening_balance,
    rows=rows,            # list of dicts from step 2
    decimals=3,
    footer="Généré automatiquement depuis Sage X3",
)
```

The renderer computes the running balance, repeats the header on every page,
prints totals and "Page x / y", and leaves Sage X3 empty dates (`1753-01-01`) blank.

## 4. Controls before sending

1. `opening_balance + totals["debit"] − totals["credit"] = totals["closing_balance"]`
2. The closing balance equals the account balance at the end date (same query as
   step 1 with `h.ACCDAT_0 <= end date`).
3. The PDF has at least the opening line and the totals line, even for an account
   without movements: say "aucun mouvement sur la période" rather than sending nothing.

## 5. Delivery (email, WhatsApp, Teams)

- Name the file explicitly: `grand_livre_<account>_<period>.pdf`.
- Send only to a recipient who is authorized for accounting data; a messaging
  agent must check its allow-list before attaching a ledger.
- Put the key figures in the message itself (opening, debit, credit, closing) so
  the reader does not need to open the PDF to get the answer.
