<p align="center">
  <img src="assets/banner.svg" alt="Sage X3 × AI — agent skills for Sage X3 ERP" width="100%">
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-22c55e.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Sage%20X3-v12-0b6fb8.svg" alt="Sage X3 v12">
  <img src="https://img.shields.io/badge/SQL%20Server-T--SQL-CC2927.svg?logo=microsoftsqlserver&logoColor=white" alt="SQL Server">
  <img src="https://img.shields.io/badge/Claude%20Code-plugin-D97757.svg" alt="Claude Code plugin">
  <img src="https://img.shields.io/badge/Agent%20Skills-6-38bdf8.svg" alt="6 skills">
  <a href="https://github.com/chekibjomni-design/sage-x3-skills/actions"><img src="https://github.com/chekibjomni-design/sage-x3-skills/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
</p>

<p align="center"><b>Teach your AI agent how Sage X3 stores data — and how to query it without getting the numbers wrong.</b></p>

---

Sage X3 has its own SQL conventions: one schema per folder, `_0` array suffixes,
empty dates stored as `1753-01-01`, debit/credit carried by a sign column, one
row per ledger. An AI agent that doesn't know them produces queries that run…
and return wrong totals. These skills fix that.

> 🇫🇷 **En français** — Des skills pour agents IA (Claude Code, Claude, OpenCode…) qui leur apprennent la structure de la base Sage X3 et la bonne façon de l'interroger : modèle de données, requêtes SQL types (CA, N vs N-1, balance âgée, stock), états financiers (balance, bilan, compte de résultat), rapprochement bancaire (relevés CFONB 120, appariement, état de rapprochement), grand livre et relevé client en PDF. [Installation ↓](#-installation)

## ✨ Skills

| Skill | What your agent learns |
|---|---|
| [`x3-data-model`](plugins/sage-x3/skills/x3-data-model/SKILL.md) | Folder schemas, X3 SQL conventions, key tables for sales, purchasing, stock and accounting, join map |
| [`x3-sql-patterns`](plugins/sage-x3/skills/x3-sql-patterns/SKILL.md) | Revenue by customer/item/month, N vs N-1, credit notes, customer aging, stock at a date, GL extract |
| [`x3-financial-statements`](plugins/sage-x3/skills/x3-financial-statements/SKILL.md) | Trial balance, balance sheet, income statement, N vs N-1 — with balancing controls |
| [`x3-bank-reconciliation`](plugins/sage-x3/skills/x3-bank-reconciliation/SKILL.md) | Bank GL lines, CFONB 120 parser, chronological matching, fee grouping, reconciliation statement |
| [`x3-general-ledger-pdf`](plugins/sage-x3/skills/x3-general-ledger-pdf/SKILL.md) | General ledger (grand livre) of an account as a paginated PDF: opening balance, running balance, totals, controls — ready for email or WhatsApp |
| [`x3-customer-statement`](plugins/sage-x3/skills/x3-customer-statement/SKILL.md) | Customer statement (relevé client) as a PDF: full period or open items with due dates, balance checks |

Each skill is plain Markdown — readable by humans, loaded on demand by agents. See a generated ledger PDF (fictitious data): [examples/grand-livre-demo.pdf](examples/grand-livre-demo.pdf).

## 🛒 Also on Agensi

The free skills in this repository are also listed on [Agensi](https://agensi.io/creators/chekib-jomni), a marketplace for AI agent skills. You can load them from Claude, ChatGPT, Cursor and other MCP-compatible agents without cloning this repo.

Four advanced finance skills, built on the same `x3-data-model`, are available on Agensi only.

| Listing | What it does | Price |
|---|---|---|
| [Sage X3 SQL, Financial Statements & Bank Reconciliation](https://agensi.io/skills/sage-x3-sql-financial-statements-bank-reconciliation) | The skills in this repository | Free |
| [Sage X3 Aging by Due Date: Overdue Customers & Suppliers](https://agensi.io/skills/sage-x3-aging-by-due-date-overdue-customers-suppliers) | Customer and supplier aging by due date, checked against the general ledger | $19 |
| [Sage X3 Stock Valuation at Any Date & Dormant Stock](https://agensi.io/skills/sage-x3-stock-valuation-at-any-date-dormant-stock) | Inventory value today or at any past date, dormant stock, reconciled with inventory accounts | $19 |
| [Sage X3 VAT Return Worksheet with Invoice Cross-Check](https://agensi.io/skills/sage-x3-vat-return-worksheet-with-invoice-cross-check) | The figures behind your VAT return, with VAT accounts cross-checked against invoices | $19 |
| [Sage X3 Month-End Closing Controls Checklist](https://agensi.io/skills/sage-x3-month-end-closing-controls-checklist) | A 9-point pass/fail checklist before you close the month | $19 |
| [Sage X3 Pro Pack: Aging, Stock, VAT & Closing (4 skills)](https://agensi.io/skills/sage-x3-pro-pack-aging-stock-vat-closing-4-skills) | The four skills above in one bundle | $39 |

## 🚀 Installation

### Claude Code (plugin)

```bash
/plugin marketplace add chekibjomni-design/sage-x3-skills
/plugin install sage-x3@sage-x3-skills
```

Then just ask: *"Give me revenue by customer for Q3, credit notes deducted, from folder PROD."*

### Any agent that supports Agent Skills (Claude, OpenCode, …)

Copy the folders from `plugins/sage-x3/skills/` into your agent's skills directory,
for example:

```bash
git clone https://github.com/chekibjomni-design/sage-x3-skills
cp -r sage-x3-skills/plugins/sage-x3/skills/* ~/.claude/skills/
```

### Connect to the database

Pair these skills with [**sage-x3-connector**](https://github.com/chekibjomni-design/sage-x3-connector),
a single-file Python ODBC module (named instance, explicit port, WSL2 gateway, read-only mode).

## 🛡️ Principles

- **Read-only.** The skills never write to X3 tables.
- **Ask, don't guess.** Folder, ledger, credit-note codes and account ranges are asked from the user.
- **Controls built in.** Trial balance sums to zero, assets = liabilities, bank = books to the cent.
- **Parameterized SQL.** No string concatenation.
- **No customer data.** Everything here is generic and anonymized.

## 🗺️ Roadmap

- [x] Data model, SQL patterns, financial statements, bank reconciliation
- [x] General ledger and customer statement as PDF
- [ ] Cost of goods / inventory valuation
- [ ] Payroll journal entry from payroll export
- [ ] Tunisian tax declarations (RS, TFP, FOPROLOS)
- [ ] `sage-x3-mcp` — read-only MCP server for Sage X3

## 🤝 Contributing

Corrections from people who run Sage X3 every day are the most valuable
contributions: a column that changed in your version, a convention missing, a
query that can be made faster. See [CONTRIBUTING.md](CONTRIBUTING.md).

## 📄 License

[MIT](LICENSE) © Chekib Jomni. Sage and Sage X3 are trademarks of The Sage Group plc. This project is independent and not affiliated with Sage.
