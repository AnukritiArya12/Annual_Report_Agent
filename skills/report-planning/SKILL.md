---
name: report-planning
description: How to scope a report, study 2-3 reference reports for structure only, decide which chapters and topics to include or skip, and write the outline with topic checklists, data needs, figures and depth targets. Use in Phase 1, after the brief exists and before any evidence is gathered or any chapter is written.
---

# Report Planning (benchmark and outline)

Read `references/chapter-catalog.md` first. It lists the standard chapters of an annual report, what each contains, typical data, figures, and industry and jurisdiction add-ons. It is a menu of ideas, not a template.

## Steps
1. **Read** `notes/00_brief.md`. Decide the sector key (for example "it services", "private bank", "pharmaceuticals").
2. **Memory first.** Call `get_industry_playbook(sector)`. If one exists, treat it as a starting outline, then still check it against one fresh reference or the catalog. If none exists, do steps 3-4 fully.
3. **Choose 2-3 references.** Same industry and region, comparable scale, publishing a full annual report, not the target company. Find them with `search_company_sources` ("largest <industry> companies <country> annual report"). Prefer tier 1-2 PDF links. Get domain approval (`human-approval`), then call `study_reference_outline(url)` for each. It returns headings and page positions only.
   If an outline cannot be fetched: use `research_industry_peers(sector)` (a built-in list, not the internet), the catalog and general knowledge of annual reports, and record that limitation.
4. **Compare and decide.** In `notes/01_reference_study.md` write a table: topic | reference A | B | C | decision (include / merge / skip) | reason.
   - In two or more references: include by default.
   - In one reference only: include if it fits this company.
   - Does not fit (for example banking chapters for an IT company): skip and say why.
   - Specific to this company's business (its segments, products, markets, regulation): add.
   Page positions show how long each reference chapter is. Use them as a depth hint only.
5. **Requirements.** Call `resolve_company_identity` for the governing framework. List the disclosures that framework and the listing rules require (the built-in registry is a screening aid). Mark each "verify from the authoritative source". Never claim compliance.
6. **Write the outline** to `notes/02_outline.md`:
   ```
   # Outline: <Company> <FY>   (industry | scale | scope | framework | first-year?)
   ## 01_company_profile - Company profile and history
   Purpose: ...
   Scope: consolidated | standalone | both
   Topics: - ... - ...
   Data needed: ...
   Figures / graphs: ...
   Writer: section_writer | financial_analyst      Depth: small / medium / large (target words)
   ```
   Size by scale (starting points — real annual reports are comprehensive):
   - **Large (any listed company, any company with a published annual report or filing, any conglomerate):** **26-40 chapters of 2,000-4,000 words each (about 100-250 pages at ~500 words per rendered page).**
   - **Mid-size unlisted with some public detail:** 16-24 chapters of 1,500-3,000 words (about 50-120 pages).
   - **Small or private / first-year, with no public filings and evidence only from management:** 8-14 chapters of 800-1,500 words (about 15-40 pages). Never choose this class just because evidence is thin so far: first ingest the full filings.
   Split large themes into granular, dedicated chapters—never cram multiple business segments into one chapter or all accounting notes into one short chapter: give each major business segment its own chapter, separate Board's Report, Corporate Governance, Risk Management, Sustainability/ESG/BRSR, MD&A, Consolidated Financial Statements, Standalone Financial Statements (when scope is standalone, make the whole report standalone; when consolidated and parent-entity data exists, include a dedicated Standalone Financial Statements chapter), Significant Accounting Policies & Balance Sheet Notes, P&L / Segment / Related-Party & Contingent Notes, Independent Auditor's Report, Multi-Year Financial Summary, Shareholder Information, and Appendices.
   Order: front matter & overview, leadership & strategy, macro & operating environment, business segment reviews, technology/operations, people & ESG/sustainability, governance & risk, statutory disclosures & MD&A, financial statements (consolidated and/or standalone), notes to accounts, auditor's report, multi-year summary & shareholder info, appendices.
7. **Plan visuals** per chapter: candidate data graphs (KPI overview, multi-year revenue/profit trend, segment revenue & EBITDA mix, margin/return trends, regional split, capex/debt, workforce, emissions). Do NOT plan external photo/picture downloads (`fetch_image`); all visuals must be data-driven graphs generated and embedded directly inside the report, plus structured Markdown tables.
8. **Save memory.** Call `save_industry_playbook(sector, markdown)` with the structure you settled on: chapters, topics, typical figures and graphs, jurisdiction notes. Structure only. No company facts or numbers.
9. **Check size.** Call `check_outline_progress()`. If `outline_too_small` is true, split chapters further and save the outline again.
10. **Return** at most 150 words: chapters count, estimated total page range, key decisions, file paths.

## Rules
- References give structure and topic ideas only: never their wording, numbers, company names or pictures.
- A topic with no evidence later is not removed. It gets a gap line.
- First-time or private company: same steps. The references still decide the structure.