---
name: x3-data-model
description: Sage X3 database structure and SQL conventions (folder schema, _0 array suffixes, empty dates, debit/credit sign) plus the key tables for sales, purchasing, stock and accounting. Use whenever you read or write SQL against a Sage X3 database, or the user mentions an X3 table such as SINVOICE, GACCENTRYD, BPCUSTOMER, ITMMASTER or STOJOU.
---

# Sage X3 data model

Sage X3 stores each **folder** (dossier) in its own SQL Server schema. The
conventions below apply to every table; get them wrong and totals are silently
wrong.

## Before writing any query

1. Ask for the **folder name** (the schema, e.g. `PROD`, `TEST`). Never guess it.
2. Confirm columns exist: `SELECT TOP 0 * FROM <FOLDER>.<TABLE>`. Columns vary
   between X3 versions and customizations.
3. Work read-only. Never `UPDATE`/`INSERT`/`DELETE` an X3 table: X3 keeps
   derived data (balances, stock, matching) that SQL writes would corrupt.

## Conventions

| Convention | Rule |
|---|---|
| Schema | `<FOLDER>.<TABLE>` |
| Array suffix | Every column ends with `_0`, `_1`… (`ACC_0`, `CCE_0`, `CCE_1`). `_0` is the first value; dimension fields use several indexes. |
| Empty date | `1753-01-01`, never `NULL`. Filter `> '1753-01-01'`. |
| Empty text | `''` (or spaces), never `NULL`. Use `LTRIM(RTRIM(col)) = ''`. |
| Local menus | Statuses and types are integers (e.g. `STA_0`). The label is in the X3 translation tables; ask the user or map with `CASE`. |
| Debit / credit | `GACCENTRYD.SNS_0` = `1` debit, `-1` credit. Amounts are positive; signed amount = `SNS_0 * AMTLED_0`. |
| Ledgers | One entry exists once per ledger (`LED_0`). Always filter on one ledger. |
| Currency | `AMTLED_0` = ledger currency, `AMTCUR_0` = transaction currency. |
| Site / company | `FCY_0` = site, `CPY_0` = company. Filter both in multi-company folders. |

## Key tables

### Sales
| Table | Content | Key columns |
|---|---|---|
| `SINVOICE` | Invoice / credit note headers | `NUM_0`, `SIVTYP_0` (folder-defined type, e.g. invoice vs credit note), `STA_0`, `BPR_0`, `BPRNAM_0`, `ACCDAT_0`, `CUR_0`, `AMTNOT_0`, `AMTATI_0`, `FCY_0` |
| `SINVOICED` | Invoice lines | `NUM_0`, `ITMREF_0`, `QTYSTU_0`, `AMTNOTLIN_0`, `AMTTAXLIN_0` |
| `SORDER` | Order headers | `SOHNUM_0`, `BPCORD_0`, `ORDDAT_0`, `SALFCY_0` |
| `SORDERQ` | Order lines | `SOHNUM_0`, `SOPLIN_0`, `ITMREF_0`, `QTY_0` |
| `BPCUSTOMER` | Customers | `BPCNUM_0`, `BPCNAM_0` |

### Purchasing
| Table | Content | Key columns |
|---|---|---|
| `BPSUPPLIER` | Suppliers | `BPSNUM_0`, `BPSNAM_0` |
| `PORDER` / `PORDERQ` | Purchase order headers / lines | `POHNUM_0`, `BPSNUM_0`, `ITMREF_0` |
| `PINVOICE` | Supplier invoice headers | `NUM_0`, `BPR_0`, `ACCDAT_0` |

### Stock
| Table | Content | Key columns |
|---|---|---|
| `ITMMASTER` | Items | `ITMREF_0`, `ITMDES1_0`, `TCLCOD_0` (category), `STU_0` (stock unit) |
| `ITMMVT` | Stock totals per item and site | `ITMREF_0`, `STOFCY_0`, `PHYSTO_0` |
| `STOJOU` | Stock movement journal | `ITMREF_0`, `STOFCY_0`, `IPTDAT_0`, `QTYSTU_0`, `TRSTYP_0` |

### Accounting
| Table | Content | Key columns |
|---|---|---|
| `GACCENTRY` | Journal entry headers | `TYP_0`, `NUM_0`, `ACCDAT_0`, `JOU_0`, `FCY_0`, `CPY_0` |
| `GACCENTRYD` | Journal entry lines | `TYP_0`, `NUM_0`, `LIN_0`, `LED_0`, `ACC_0`, `BPR_0`, `SNS_0`, `AMTLED_0`, `AMTCUR_0`, `MTC_0` (matching code) |
| `GACCOUNT` | Chart of accounts | `COA_0`, `ACC_0`, `DES_0` — join on `COA_0` too when several charts exist |

## Join map

```
SINVOICE.NUM_0  ── SINVOICED.NUM_0
SINVOICE.BPR_0  ── BPCUSTOMER.BPCNUM_0
SINVOICED.ITMREF_0 ── ITMMASTER.ITMREF_0
GACCENTRY.(TYP_0, NUM_0) ── GACCENTRYD.(TYP_0, NUM_0)
GACCENTRYD.ACC_0 ── GACCOUNT.ACC_0 (+ COA_0)
```

For ready-made queries see the `x3-sql-patterns` skill.
