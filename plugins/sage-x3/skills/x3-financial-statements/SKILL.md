---
name: x3-financial-statements
description: Build a trial balance, balance sheet and income statement (P&L) from Sage X3 accounting entries, with N vs N-1 comparison and control checks. Use when the user asks for a balance (balance générale), bilan, compte de résultat, P&L, or period comparison from Sage X3 data.
---

# Financial statements from Sage X3

Build everything from `GACCENTRYD` + `GACCENTRY` (see `x3-data-model`). Do not
trust pre-aggregated tables unless the user confirms they are up to date.

## Inputs to ask for

- Folder (schema), company (`CPY_0`) and ledger (`LED_0`)
- Fiscal year start and end dates, and the closing date
- Chart of accounts in use (French PCG, Tunisian SCE, IFRS…) and its class ranges
- Whether closing entries (clôture / à-nouveaux) are already posted for N-1

## Step 1 — Trial balance

```sql
DECLARE @start date = ?, @end date = ?, @ledger varchar(10) = ?;

SELECT d.ACC_0,
       SUM(CASE WHEN h.ACCDAT_0 <  @start THEN d.SNS_0 * d.AMTLED_0 ELSE 0 END) AS opening,
       SUM(CASE WHEN h.ACCDAT_0 >= @start AND d.SNS_0 = 1  THEN d.AMTLED_0 ELSE 0 END) AS period_debit,
       SUM(CASE WHEN h.ACCDAT_0 >= @start AND d.SNS_0 = -1 THEN d.AMTLED_0 ELSE 0 END) AS period_credit,
       SUM(d.SNS_0 * d.AMTLED_0) AS closing
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = @ledger
  AND h.ACCDAT_0 <= @end
GROUP BY d.ACC_0
ORDER BY d.ACC_0;
```

Opening balances: income and expense accounts reset each fiscal year. If the
query mixes several years, restrict P&L classes to `ACCDAT_0 >= @start`.

**Control:** `SUM(closing)` over all accounts must be `0`. If not, an entry is
unbalanced or a ledger filter is missing. Stop and report.

## Step 2 — Map accounts to statement lines

Never hard-code a mapping silently. Build a mapping table (account prefix →
statement line) and show it to the user. Typical classes in French PCG and
Tunisian SCE:

| Class | Statement |
|---|---|
| 1 | Equity and long-term liabilities (balance sheet) |
| 2 | Fixed assets (balance sheet) |
| 3 | Inventories (balance sheet) |
| 4 | Third parties — receivables or payables depending on the balance sign |
| 5 | Cash and financial accounts (balance sheet) |
| 6 | Expenses (P&L) |
| 7 | Income (P&L) |

Class 4 and bank accounts go to assets when the balance is debit and to
liabilities when credit: classify **per account**, after aggregation.

## Step 3 — Statements

- **Income statement:** sum classes 6 and 7 over the period; net result =
  −(sum of signed amounts of classes 6 and 7).
- **Balance sheet:** closing balances of classes 1–5 plus the current-year
  result in equity.

**Controls:**
1. Total assets = total liabilities + equity (to the unit).
2. Net result in the P&L = result line in the balance sheet.
3. Totals match the X3 standard trial balance print for the same parameters.

## Step 4 — N vs N-1

Run Step 1 twice (same dates shifted one year), join on account, and show
`N`, `N-1`, variance and variance % (blank when N-1 = 0). Comment only
material variances; ask the user for the materiality threshold.

## Output

Present figures in the ledger currency, with thousand separators, negative
numbers in parentheses, and the period, company and ledger in the title.
