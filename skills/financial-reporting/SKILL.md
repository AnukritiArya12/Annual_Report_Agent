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

## 2. Statements (Consolidated and Standalone)
- `get_statement_table(kind)` (`income_statement`, `balance_sheet`, `cash_flow`) may return a short highlights table built from the ledger or a full table from a filing. Check the heading. Never call a highlights table "the balance sheet".
- **Full Statements:** Always run `search_evidence` (`k=12`) for `"Balance Sheet"`, `"Statement of Profit and Loss"` / `"Income Statement"`, `"Statement of Cash Flows"`, and `"Statement of Changes in Equity"` to reproduce the **complete, multi-year line-item statements** from the filings, with exact units, currency, note references, and page numbers.
- **Scope Discipline (Standalone vs Consolidated):**
  - When session scope is **`standalone`**: every statement, ratio, ledger metric, and analysis must strictly use **Standalone** (parent entity) figures. Never mix consolidated numbers in.
  - When session scope is **`consolidated`**: present full **Consolidated** statements AND, whenever standalone figures exist in the evidence, also include a dedicated **Standalone Financial Statements / Key Differences** chapter or section so standalone scope is thoroughly covered and clearly separated.
- If a full statement is not in the evidence, say so explicitly. Do not rebuild it from memory.

## 3. Adding a missed fact
Call `record_verified_fact(key, value, period, source_doc_id, chunk_id, page, currency, unit)` only for a number you found in a retrieved chunk that the ledger missed. Use the `doc_id` and `chunk_id` from the search result and the core key names (`revenue`, `net_profit`, ...). Never record "Not disclosed", an estimate, a figure from memory, management answers or peer data.

## 4. Periods, units, currency
- Prior-period figures come from cited tables. If they are not in the evidence say "Not disclosed...". Never estimate.
- Keep the source's number format (10,71,174 in Indian grouping equals 1,071,174). Do not mix lakh, crore, thousand and million without stating the conversion. Do not convert currency unless the source gives the rate.
- Headline figures (revenue, profit) must be identical everywhere in the report.

## 5. Chapters you write (in full depth)
- **Management discussion and analysis:** results and drivers, segment-by-segment revenue/EBITDA/margins, cost structure analysis, liquidity and capital resources, debt & maturity profile, capex, dividends, comprehensive key ratios table (profitability, liquidity, leverage, efficiency, shareholder returns), outlook and financial risks. Explain why numbers moved, from the evidence.
- **Financial statements (Consolidated & Standalone as applicable):** complete multi-year Balance Sheet, Income Statement (P&L), Cash Flow Statement (Operating, Investing, Financing), and Statement of Changes in Equity as reported, with scope and framework (Ind AS, IFRS, US GAAP).
- **Notes to financial statements (detailed):** material accounting policies, revenue disaggregation, segment reporting reconciliation, property/plant/equipment & intangibles, borrowings & debt covenants, leases, income taxes & deferred tax, EPS (basic & diluted), employee benefits, related-party transactions, contingent liabilities & commitments, financial risk management (FX, interest, credit, liquidity), and subsequent events. Split into two chapters if extensive.
- **Independent Auditor's Report:** audit opinion, basis for opinion, Key Audit Matters (KAMs) with auditor's response, and emphasis of matter / regulatory reporting (e.g. CARO / ICFR / SOX 404).
- **Five-year / Multi-year summary and shareholder information:** historical financial trajectory, stock exchange listings, price/volume range, shareholding pattern, dividend history, investor contacts.

## 6. Ratios
Derive only from verified figures and show the formula and inputs: `ROE = Net profit (X) / Average equity (Y) = Z% [Derived]`. Always state whether inputs are Consolidated or Standalone.

## 7. Sector frameworks (generic across industries)
- **Corporate / Manufacturing / Conglomerate:** revenue, operating profit (EBIT/EBITDA), PBT, PAT, segment revenue & EBITDA reconciliation, capacity & utilization, working capital cycle.
- **Bank / NBFC / Financial Institution:** interest earned & expended, NII, NIM, non-interest income, PPOP, provisions; CASA ratio; GNPA, NNPA, PCR, slippages; CRAR, CET1, Tier 1; LCR, NSFR. Take from `search_evidence` with page citations. Never use COGS or inventory.
- **Insurance:** gross/net written premium by line, claims ratio, expense ratio, combined ratio, solvency ratio, embedded value, AUM, persistency.
- **IT services / SaaS / Tech:** revenue by service line, industry vertical and geography, constant-currency growth, operating margin, headcount, attrition, utilisation, TCV / order book, ARR, NRR.
- **Retail / Telecom / Energy / Pharma / Real Estate:** use sector-specific operational KPIs (same-store sales, ARPU/subscribers, GRM/MMT/MW, R&D pipeline/approvals, presales/backlog) from the evidence.

## 8. Graphs (embedded in chapters)
Use `make_data_chart` with values copied exactly from cited chunks (same unit and format as the source). The ledger holds one period per metric, so take multi-year and segment series from tables found with `search_evidence`. Always **embed the returned `![...](fig_xxx.png)` line directly in your drafted chapter** where the data is discussed. If the tool refuses a value, fix it from the chunk. Never round, convert or estimate to make a chart work. See `visuals-and-figures`.

## 9. Before saving
Run `verify_financials(markdown)` on every section with tables and fix every error. Then follow `section-writing` for saving and checking.