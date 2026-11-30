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
   # Outline: <Company> <FY>   (industry | scale | framework | first-year?)
   ## 01_company_profile - Company profile and history
   Purpose: ...
   Topics: - ... - ...
   Data needed: ...
   Figures / graphs: ...       Pictures: ...
   Writer: section_writer | financial_analyst      Depth: small / medium / large
   ```
   Size by scale (starting points): small or private, 6-10 chapters of 300-800 words; mid-size, 10-14 chapters of 600-1,200 words; large or listed, 14-20 chapters of 800-2,000 words. Split big themes (each business segment gets its own chapter or sub-section). Order: overview, strategy and market, business review, people and society, governance and risk, financial, statutory, appendices.
7. **Plan visuals** per chapter: candidate graphs (segment mix, multi-year trend, regional split, workforce, emissions) and pictures (logo, headquarters, leadership, flagship products, facilities). They are created later only when verified evidence or a permitted source exists.
8. **Save memory.** Call `save_industry_playbook(sector, markdown)` with the structure you settled on: chapters, topics, typical figures and graphs, jurisdiction notes. Structure only. No company facts or numbers.
9. **Return** at most 150 words: chapters count, key decisions, file paths.

## Rules
- References give structure and topic ideas only: never their wording, numbers, company names or pictures.
- A topic with no evidence later is not removed. It gets a gap line.
- First-time or private company: same steps. The references still decide the structure.