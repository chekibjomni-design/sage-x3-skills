---
name: x3-bank-reconciliation
description: Reconcile Sage X3 bank accounts against bank statements - extract the bank GL lines, parse CFONB 120 statements (.dat) or Excel exports, match entries by amount and date with chronological ranking, and produce the reconciliation statement (état de rapprochement). Use when the user mentions rapprochement bancaire, bank reconciliation, CFONB, relevé bancaire or unmatched bank entries in Sage X3.
---

# Bank reconciliation with Sage X3

## 1. Get the accounting side

Bank GL lines for one bank account and period (see `x3-data-model`):

```sql
SELECT h.ACCDAT_0 AS date, d.TYP_0, d.NUM_0, d.LIN_0, d.BPR_0,
       d.SNS_0 * d.AMTLED_0 AS signed_amount,   -- + = money in for the company
       d.MTC_0
FROM <FOLDER>.GACCENTRYD d
JOIN <FOLDER>.GACCENTRY  h ON h.TYP_0 = d.TYP_0 AND h.NUM_0 = d.NUM_0
WHERE d.LED_0 = ? AND d.ACC_0 = ? AND h.ACCDAT_0 BETWEEN ? AND ?;
```

Sign rule: a debit on the bank account is money in for the company, and it is
a **credit** on the bank statement. Convert both sides to "money in = positive"
before matching.

## 2. Get the bank side

### CFONB 120 (`.dat`, fixed width, 120 characters per line)

| Positions | Field |
|---|---|
| 1–2 | Record code: `01` opening balance, `04` movement, `05` complement, `07` closing balance |
| 3–7 | Bank code |
| 12–16 | Branch code |
| 17–19 | Currency |
| 20 | Number of decimals |
| 22–32 | Account number |
| 35–40 | Operation date `DDMMYY` |
| 43–48 | Value date `DDMMYY` |
| 49–79 | Label |
| 91–104 | Amount, last character is a signed digit |
| 105–120 | Reference |

Last character of the amount: `{` = +0, `A`–`I` = +1…+9, `}` = −0, `J`–`R` = −1…−9.
Positive = credit on the statement = money in.

```python
from datetime import datetime
from decimal import Decimal

_POS = {"{": 0, **{c: i for i, c in enumerate("ABCDEFGHI", 1)}}
_NEG = {"}": 0, **{c: i for i, c in enumerate("JKLMNOPQR", 1)}}

def parse_amount(field: str, decimals: int) -> Decimal:
    last = field[-1]
    sign, digit = (1, _POS[last]) if last in _POS else (-1, _NEG[last])
    value = Decimal(field[:-1] + str(digit)) / (10 ** decimals)
    return sign * value

def parse_cfonb120(path: str, encoding: str = "latin-1"):
    rows = []
    with open(path, encoding=encoding) as f:
        for line in f:
            line = line.rstrip("\r\n").ljust(120)
            if line[0:2] == "04":
                dec = int(line[19])
                rows.append({
                    "account": line[21:32].strip(),
                    "date": datetime.strptime(line[34:40], "%d%m%y").date(),
                    "value_date": datetime.strptime(line[42:48], "%d%m%y").date(),
                    "label": line[48:79].strip(),
                    "amount": parse_amount(line[90:104], dec),
                    "reference": line[104:120].strip(),
                })
            elif line[0:2] == "05" and rows:
                rows[-1]["label"] += " " + line[48:118].strip()  # complement record (positions 49-118)
    return rows
```

Check: opening balance (`01`) + sum of movements = closing balance (`07`).

### Excel / CSV exports

Ask which columns hold date, label, debit, credit (or signed amount). Normalize
to the same shape as above. Watch for amounts stored as text with spaces or
commas as decimal separators.

## 3. Match

1. **Key** = absolute amount rounded to the cent (+ sign after normalization).
   Apply `abs()` consistently on both sides, otherwise nothing matches.
2. Within each key, **sort both sides by date, then rank** (1, 2, 3…), and match
   rank to rank. Sorting before ranking is essential: the oldest GL line must
   pair with the oldest bank line.
3. Optional tolerance: accept a match only if dates are within N days (ask the
   user, typically 5–10).
4. **Bank fees**: group small fee lines (commissions, TVA on fees) by month and
   match the total against the monthly fee entry in X3.
5. Leftovers go to manual review. A manual match of several lines is valid only
   if the selected amounts **sum to zero** after sign normalization.

## 4. Reconciliation statement (état de rapprochement)

```
Balance per bank statement at closing date
 + deposits in the books, not yet on the statement
 − payments in the books, not yet on the statement
 ± bank movements not yet booked (fees, transfers received…)
 = Balance per books (GL bank account at closing date)
```

The two sides must agree to the cent. List every reconciling item with date,
label and amount, and carry unmatched items into the next period.
