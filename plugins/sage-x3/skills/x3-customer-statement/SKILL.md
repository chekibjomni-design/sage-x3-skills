---
name: x3-customer-statement
description: Produce a customer account statement (relevé de compte client) from Sage X3 as a PDF - invoices, credit notes and payments over a period with opening and closing balance, or only the open items with due dates and overdue days. Use when the user asks for a relevé client, a customer statement, what a customer still owes, unpaid invoices of a customer, or a statement to send to a customer by email or WhatsApp.
---

# Customer statement (relevé de compte client) from Sage X3

Read `x3-data-model` first. A customer statement is the general ledger of the
customer's control account, filtered on that customer (`BPR_0`).

## Inputs to ask for

- Folder (schema), ledger (`LED_0`), company (`CPY_0`) if several
- Customer code (`BPCNUM_0`) — or a name to look up in `BPCUSTOMER.BPCNAM_0`
- Customer control account(s), usually the `411…` accounts: ask, never assume
- Statement type:
  - **Full statement** — all movements over a period with opening balance
  - **Open items** — only unmatched lines, with due dates and days overdue
- Number of decimals of the currency

## Customer header

```sql
SELECT BPCNUM_0, BPCNAM_0 FROM <FOLDER>.BPCUSTOMER WHERE BPCNUM_0 = ?;
```

Addresses live in the business-partner address table; ask whether the user
wants the address on the statement before querying it.

## A. Full statement over a period

Opening balance:

```sql
SELECT SUM(d.SNS_0 * d.AMTLED_0)
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = ? AND d.BPR_0 = ? AND d.ACC_0 LIKE ? + '%'
  AND h.ACCDAT_0 < ?;
```

Movements:

```sql
SELECT h.ACCDAT_0 AS date, h.JOU_0 AS journal, d.NUM_0 AS piece, d.DES_0 AS label,
       CASE WHEN d.SNS_0 = 1  THEN d.AMTLED_0 ELSE 0 END AS debit,    -- invoices
       CASE WHEN d.SNS_0 = -1 THEN d.AMTLED_0 ELSE 0 END AS credit,   -- payments, credit notes
       d.MTC_0 AS lettrage
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = ? AND d.BPR_0 = ? AND d.ACC_0 LIKE ? + '%'
  AND h.ACCDAT_0 BETWEEN ? AND ?
ORDER BY h.ACCDAT_0, d.NUM_0, d.LIN_0;
```

## B. Open items with due dates

Same lines, filtered on `LTRIM(RTRIM(d.MTC_0)) = ''` (not matched) and up to the
statement date. Due dates are stored per installment in the open-items /
due-date table of the folder: check its name and columns with the user (or with
`SELECT TOP 0 *`) before joining, and fall back to the document date when it is
not available. Days overdue = statement date − due date, blank if not yet due.

Limitation to state on the statement: matching (`MTC_0`) reflects the situation
**today**; a statement "as at" a past date may show items that were matched later.

## Render the PDF

Use `scripts/render_account_pdf.py` (same renderer as the general ledger skill,
`pip install reportlab`):

```python
from render_account_pdf import render_account_pdf

totals = render_account_pdf(
    "releve_client_C00123_2026-03-31.pdf",
    title="Relevé de compte — <customer name> (<customer code>)",
    meta=["Au 31/03/2026", "Société : <company>"],
    opening_balance=opening,      # 0 for an open-items statement
    rows=rows,                    # add "due_date" to each row for type B
    show_due_date=True,           # type B
    decimals=3,
    footer="Merci de nous signaler toute différence sous 15 jours.",
)
```

## Controls before sending

1. Closing balance = customer balance on the control account at the statement date.
2. For type B, the sum of open items = the same balance (if not, some lines are
   partially matched: say so).
3. Check the customer code and name on the title page: a statement sent to the
   wrong customer is a data leak.

## Delivery

- File name: `releve_client_<code>_<date>.pdf`.
- Put the balance due and the number of overdue invoices in the message body.
- A messaging agent sends a statement only to an authorized internal user, or to
  the customer's registered contact if the user explicitly asks for it.
