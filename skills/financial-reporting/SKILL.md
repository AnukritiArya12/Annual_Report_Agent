---
name: financial-reporting
description: How to build and verify the facts ledger, present financial statements, ratios, management discussion and notes without numerical errors, and use sector-specific financial frameworks. Use in Phase 3, whenever a chapter contains a financial number, table or ratio, and for every financial chapter.
---

# Financial Reporting (financial analyst)

Code owns the numbers. You explain them.

## 1. The ledger
- Call `build_facts_ledger(force=True)`. It returns `facts_added`, `total_facts`, `conflicts` and `missing_core_keys`.
- The ledger holds about 13 core metrics, one value for the target period, found by text matching. It can still capture the wrong thing (a percentage or a heading word). Before using a ledger value, open its cited chunk (`get_canonical_facts` gives `chunk_id` and `page`; read the chunk with `search_evidence`).
- The ledger does not store currency or unit. Take them from the table header or text and always state them.
- Conflicts: explain them (different scope, restated figure, different source) or disclose them. Never hide one.

## 2. Statements
- `get_statement_table(kind)` (`income_statement`, `balance_sheet`, `cash_flow`) may return a short highlights table built from the ledger or a full table from a filing. Check the heading. Never call a highlights table "the balance sheet".
- For full statements find the table with `search_evidence` and reproduce it exactly, with its page.
- If the statements are not in the evidence, say so. Do not rebuild them from memory.

## 3. Adding a missed fact
Call `record_verified_fact(key, value, period, source_doc_id, chunk_id, page, currency, unit)` only for a number you found in a retrieved chunk that the ledger missed. Use the `doc_id` and `chunk_id` from the search result and the core key names (`revenue`, `net_profit`, ...). Never record "Not disclosed", an estimate, a figure from memory, management answers or peer data.

## 4. Periods, units, currency
- Prior-period figures come from cited tables. If they are not in the evidence say "Not disclosed...". Never estimate.
- Keep the source's number format (10,71,174 in Indian grouping equals 1,071,174). Do not mix lakh, crore, thousand and million without stating the conversion. Do not convert currency unless the source gives the rate.
- Headline figures (revenue, profit) must be identical everywhere in the report.

## 5. Chapters you write
- **Management discussion and analysis:** results and drivers, segment results, costs, liquidity and capital resources, capex, dividends, key ratios, outlook and risks. Explain why numbers moved, from the evidence.
- **Financial statements:** the statements as reported, with scope and framework (consolidated or standalone, Ind AS, IFRS, US GAAP).
- **Notes:** the policies and notes the evidence contains (revenue recognition, segments, borrowings, tax, EPS, contingencies, related parties, subsequent events).
- **Five-year summary and shareholder information** when the evidence has them.

## 6. Ratios
Derive only from verified figures and show the formula and inputs: `ROE = Net profit (X) / Average equity (Y) = Z% [Derived]`.

## 7. Sector frameworks
- **Corporate:** revenue, operating profit (EBIT or EBITDA), profit before tax, net profit. Segments should add up to the group where the source says so. Conglomerates: each segment's revenue and EBITDA with its own growth.
- **Bank:** interest earned and expended, NII, NIM, non-interest income, PPOP, provisions; CASA ratio; GNPA, NNPA, PCR; CRAR, CET1; LCR, NSFR. These are not in the ledger: take them from `search_evidence` with page citations. Never use COGS or inventory.
- **IT services:** revenue by service line, vertical and geography, operating margin, headcount, attrition, utilisation, order book.

## 8. Graphs
Use `make_data_chart` with values copied exactly from cited chunks (same unit and format as the source). The ledger holds one period per metric, so take multi-year and segment series from tables found with `search_evidence`. If the tool refuses a value, fix it from the chunk. Never round, convert or estimate to make a chart work. See `visuals-and-figures`.

## 9. Before saving
Run `verify_financials(markdown)` on every section with tables and fix every error. Then follow `section-writing` for saving and checking.