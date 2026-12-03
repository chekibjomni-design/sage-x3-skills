---
name: x3-sql-patterns
description: Ready-to-adapt SQL Server queries for Sage X3 reporting - sales revenue by customer/item/month, year-over-year (N vs N-1), credit notes, customer open items and aging, stock at a date, general ledger extract. Use when the user asks for sales statistics, revenue, turnover (CA), customer balances, aging, stock levels or a ledger extract from Sage X3.
---

# Sage X3 SQL patterns

Read `x3-data-model` first for the conventions. In every query below:

- replace `<FOLDER>` with the X3 folder (schema) given by the user;
- pass values as parameters (`?` with pyodbc, `@p` in T-SQL), never by string concatenation;
- validate column names with `SELECT TOP 0 * FROM <FOLDER>.<TABLE>` first.

## 1. Revenue (CA) by customer and month, credit notes deducted

Invoice types are defined per folder (`SIVTYP_0`, e.g. an invoice code and a
credit-note code). **Ask the user which codes are credit notes**, then:

```sql
DECLARE @from date = ?, @to date = ?;

SELECT h.BPR_0                              AS customer,
       h.BPRNAM_0                           AS customer_name,
       FORMAT(h.ACCDAT_0, 'yyyy-MM')        AS month,
       SUM(CASE WHEN h.SIVTYP_0 IN (/* credit-note codes */) THEN -1 ELSE 1 END
           * d.AMTNOTLIN_0)                 AS revenue_excl_tax,
       SUM(CASE WHEN h.SIVTYP_0 IN (/* credit-note codes */) THEN -1 ELSE 1 END
           * d.QTYSTU_0)                    AS qty_stock_unit
FROM <FOLDER>.SINVOICE  h
JOIN <FOLDER>.SINVOICED d ON d.NUM_0 = h.NUM_0
WHERE h.ACCDAT_0 BETWEEN @from AND @to
  -- AND h.STA_0 = <validated status>   -- ask whether to exclude unvalidated invoices
GROUP BY h.BPR_0, h.BPRNAM_0, FORMAT(h.ACCDAT_0, 'yyyy-MM')
ORDER BY month, revenue_excl_tax DESC;
```

Check the result against the header total: `SUM(AMTNOT_0)` on `SINVOICE` for the
same period and signs must match the sum of lines.

## 2. Year over year (N vs N-1) by item

```sql
DECLARE @year int = ?;

WITH lines AS (
  SELECT d.ITMREF_0,
         YEAR(h.ACCDAT_0) AS yr,
         CASE WHEN h.SIVTYP_0 IN (/* credit-note codes */) THEN -1 ELSE 1 END * d.AMTNOTLIN_0 AS amt
  FROM <FOLDER>.SINVOICE  h
  JOIN <FOLDER>.SINVOICED d ON d.NUM_0 = h.NUM_0
  WHERE YEAR(h.ACCDAT_0) IN (@year, @year - 1)
)
SELECT l.ITMREF_0, i.ITMDES1_0,
       SUM(CASE WHEN yr = @year     THEN amt ELSE 0 END) AS revenue_n,
       SUM(CASE WHEN yr = @year - 1 THEN amt ELSE 0 END) AS revenue_n1,
       SUM(CASE WHEN yr = @year     THEN amt ELSE 0 END)
     - SUM(CASE WHEN yr = @year - 1 THEN amt ELSE 0 END) AS variance
FROM lines l
LEFT JOIN <FOLDER>.ITMMASTER i ON i.ITMREF_0 = l.ITMREF_0
GROUP BY l.ITMREF_0, i.ITMDES1_0
ORDER BY revenue_n DESC;
```

For a fair comparison of a year in progress, compare the same date range
(1 Jan to today vs 1 Jan to same day N-1), not full year N-1.

## 3. Customer open items and aging

Unmatched lines have an empty matching code (`MTC_0`).

```sql
DECLARE @asof date = ?, @ledger varchar(10) = ?;

SELECT d.BPR_0 AS customer,
       SUM(d.SNS_0 * d.AMTLED_0) AS open_balance,
       SUM(CASE WHEN DATEDIFF(day, h.ACCDAT_0, @asof) <= 30              THEN d.SNS_0 * d.AMTLED_0 ELSE 0 END) AS d0_30,
       SUM(CASE WHEN DATEDIFF(day, h.ACCDAT_0, @asof) BETWEEN 31 AND 60  THEN d.SNS_0 * d.AMTLED_0 ELSE 0 END) AS d31_60,
       SUM(CASE WHEN DATEDIFF(day, h.ACCDAT_0, @asof) BETWEEN 61 AND 90  THEN d.SNS_0 * d.AMTLED_0 ELSE 0 END) AS d61_90,
       SUM(CASE WHEN DATEDIFF(day, h.ACCDAT_0, @asof) > 90               THEN d.SNS_0 * d.AMTLED_0 ELSE 0 END) AS over_90
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = @ledger
  AND d.BPR_0 <> ''
  AND d.ACC_0 LIKE ? + '%'          -- customer control account prefix, ask the user
  AND LTRIM(RTRIM(d.MTC_0)) = ''
  AND h.ACCDAT_0 <= @asof
GROUP BY d.BPR_0
HAVING SUM(d.SNS_0 * d.AMTLED_0) <> 0
ORDER BY open_balance DESC;
```

Limitation: `MTC_0` reflects matching **today**, not at `@asof`. For a strict
historical aging, say so to the user.

## 4. Stock quantity at a date

```sql
SELECT s.ITMREF_0, i.ITMDES1_0, s.STOFCY_0, SUM(s.QTYSTU_0) AS qty_at_date
FROM <FOLDER>.STOJOU s
LEFT JOIN <FOLDER>.ITMMASTER i ON i.ITMREF_0 = s.ITMREF_0
WHERE s.IPTDAT_0 <= ?
GROUP BY s.ITMREF_0, i.ITMDES1_0, s.STOFCY_0
HAVING SUM(s.QTYSTU_0) <> 0;
```

Cross-check today's result with `ITMMVT.PHYSTO_0`.

## 5. General ledger extract for one account

```sql
SELECT h.ACCDAT_0, h.JOU_0, d.TYP_0, d.NUM_0, d.LIN_0, d.BPR_0,
       CASE WHEN d.SNS_0 = 1  THEN d.AMTLED_0 ELSE 0 END AS debit,
       CASE WHEN d.SNS_0 = -1 THEN d.AMTLED_0 ELSE 0 END AS credit,
       SUM(d.SNS_0 * d.AMTLED_0) OVER (ORDER BY h.ACCDAT_0, d.NUM_0, d.LIN_0
                                       ROWS UNBOUNDED PRECEDING) AS running_balance,
       d.MTC_0
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = ? AND d.ACC_0 = ? AND h.ACCDAT_0 BETWEEN ? AND ?
ORDER BY h.ACCDAT_0, d.NUM_0, d.LIN_0;
```

The running balance starts at zero: add the opening balance (sum of all lines
before the start date) when the user needs a true balance.

## Performance

- Filter on `ACCDAT_0` and `LED_0` first; these tables are large.
- Aggregate in SQL, not in Python/Excel/the front end.
- Use `WITH (NOLOCK)` only for exploratory counts, never for figures you report.
