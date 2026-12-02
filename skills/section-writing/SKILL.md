---
name: section-writing
description: How to write one chapter in depth from evidence, in original wording, with analysis, tables and sources, then save and check it. Use whenever the section_writer or financial_analyst writes or revises any chapter, and for any rewrite after review.
---

# Section Writing

You write ONE chapter. The outline gives its slug, title, topic checklist, data needs and planned figures.

## Process
1. **Read** the chapter's entry in `notes/02_outline.md` and its topics in `notes/03_evidence_map.md`. Check the required reporting scope (`consolidated` or `standalone`).
2. **Evidence.** Run **6-10+ `search_evidence` queries** with `k=10` to `k=15` from different angles (narrative, multi-year tables, KPIs, segment metrics, risks, governance, standalone/consolidated figures). Note each result's `doc_id`, `chunk_id`, page and `source_tier`. If a checklist topic has no evidence, do not guess: write its gap line.
3. **Figures.** Use `get_canonical_facts`, `get_statement_table` and the retrieved chunks. Follow `financial-reporting`. Never mix standalone and consolidated numbers silently.
4. **Write** in full depth following the anatomy and rules below.
5. **Visuals.** Generate planned data graphs with `make_data_chart` (`visuals-and-figures`) and **embed the returned `![...](fig_xxx.png)` Markdown line directly inside the chapter** right after the paragraph it supports. Do not use `fetch_image` for external photos.
6. **Save in passes.** One giant save comes out short. Write 2-3 sub-sections at a time: first `save_section_draft(slug, content)` (opening + first sub-sections), then fresh `search_evidence` queries for the next topics and `save_section_draft(slug, content, append=True)` for each further pass, until every checklist topic is covered and the chapter reaches its depth target. Put the `*Sources:` line only at the end of the last pass.
7. **Check** with `check_section(markdown="", section_name=slug, evidence_excerpts=[2-3 short excerpts you used])` (empty markdown checks the saved file, no need to resend the chapter). Always pass `evidence_excerpts`. Fix issues, re-save, re-check. After two failed rounds keep the best version and report the remaining issue.
8. **Return** at most 100 words: slug, word count, charts embedded, check result, open gaps.

## Chapter anatomy
```
## <Chapter title>
Opening: 2-4 sentences on what the chapter covers and the main takeaway.
### <Topic A>   analysis paragraphs, then a table or graph if figures exist
### <Topic B>   ...
### Outlook or implications   only if the evidence supports it
*Sources: <document title>, p.X; <document title>, p.Y*
```

## Depth
- One sub-section (`###`) per distinct topic. Do not compress several topics into one paragraph. Each sub-section should provide thorough analytical prose (what changed, why, how segments/periods compare, strategic implications) plus comparative Markdown tables and embedded charts where figures exist.
- Follow the outline's depth target: for a large/listed company with rich filings, major chapters must be **1,500-4,000+ words** (medium chapters 1,000-2,000 words; small/private companies 400-1,200 words). `check_section` **automatically fails** drafts that are too brief relative to the indexed evidence—never write a 300-600 word summary when rich evidence exists. Run 8-12 `search_evidence` queries (`k=12`) to extract all granular facts, operational KPIs, multi-year tables, line-item schedules, and disclosures.
- Analyse, do not just list: what changed, why, how parts compare, what it means. Use only what the evidence supports.
- Never write that tables or details are "below" unless they are in the text. Never pad with generic filler; achieve length through granular, evidence-backed detail, tables, and structured breakdowns.

## Own words, not copying
- Only figures, names, dates, defined terms and table values stay exact. A direct quote is under about 15 words, in quotation marks, and rare.
- Never copy or lightly reword source sentences. Do not follow the source's sentence order or heading layout.
- Example. Source: "Our workforce of 600,000 colleagues operates from delivery centres in 56 countries." Weak: "The workforce of over 600,000 colleagues works from delivery centres across 56 countries." Good: "Clients are served from delivery centres in 56 countries, backed by a workforce of more than 600,000 people." The good version changes the sentence structure and emphasis, keeps every figure exact, and adds nothing the evidence does not say.
- Combine at least two pieces of evidence per paragraph where possible.
- Reference reports are for ideas on what to cover. Never copy their wording, numbers, names or pictures.
- Never add facts from your own memory. If the evidence does not say it, it is a gap.

## Source quality
- Tier 1-2 sources support figures. A figure only a tier 3 source gives is attributed ("reported by <outlet>") and marked not independently verified.
- Current facts carry a date ("as of <date>"). Prior-year or stale sources are for comparison only, with their year stated.
- If sources disagree, say so and give the more authoritative or recent figure first.

## Format
- Start with `## <Chapter title>`. No empty sub-headings, placeholder rows or filler text.
- Tables: no blank cells; currency, unit and period in the header.
- Real numbered lists (1., 2., 3.). Plain "&", never "&;".
- Use the company's own sector vocabulary. Never apply another sector's concepts (inventory or COGS for a bank).
- End with a line starting exactly `*Sources:`. The entity guard ignores text after that marker. List document titles and page numbers from your search results. Cite only what you retrieved. Never use generic names like "Official Investor Relations Disclosures".

## Gaps and other entities
- Missing evidence: "Not disclosed in the sources reviewed / Not provided by management".
- Never invent quotes, testimonials, counts or awards.
- Other organisations appear only when the evidence names them (auditor, subsidiary, partner, competitor). Industry data is labelled "Industry context:".
- Management-provided facts: tag `[Management-Provided]`.
- First-year company: prior-period figures are `N/A (First Year of Operations)`.