---
name: validation-and-revision
description: How to review the drafted chapters before assembly (numbers, source quality, originality against the evidence, entity leakage, repetition, structure, disclosure coverage), run the fix loop, and check the final files. Use in Phase 5 and Phase 6, and whenever a chapter fails a check.
---

# Validation, Revision and Final Checks

The auditor checks and reports. Writers fix. Record results in `notes/04_review.md`.

## Checks for every chapter
1. **`check_section`** with `evidence_excerpts`: length, blank table cells, repetition against earlier chapters (limit `MAX_SECTION_OVERLAP`, default 35%), mismatches with the ledger, arithmetic, entities.
2. **`check_entities`**: other organisations that should not be there.
3. **`verify_financials`**: table sums and accounting equations, for chapters with tables.
4. **Originality against the evidence.** No tool does this, so do it by reading. For each chapter take 3 sentences, run `search_evidence` on their key phrases and compare. A sentence that repeats about 10 or more consecutive source words, and is not a figure, name or short quote, must be rewritten. Also reject chapters that follow one source's sentence order throughout.
5. **Source quality** with `get_source_register`: figures rest on tier 1-2 sources; tier 3 statements are attributed; prior-year or stale sources are used only for comparison; no source cited that was not retrieved.
6. **Consistency & Scope across chapters:** headline figures (revenue, profit, headcount, dates, names of leaders) are identical everywhere and match `get_canonical_facts`. Standalone vs Consolidated figures are never silently mixed; scope matches `notes/00_brief.md` (and standalone statements are clearly labelled when included alongside consolidated).
7. **Visuals:** every graph line comes from `make_data_chart`, has a caption and shows its source, and the file exists in the run folder. Check that every generated `fig_*.png` chart in the run folder is actually embedded inside a chapter draft (no orphaned chart files). No hand-written image links.
8. **Structure & Depth:** every chapter in `notes/02_outline.md` has a draft. Each draft starts with `## `, ends with a `*Sources:` line, has no empty sub-headings, and does not promise tables that are absent. Flag any chapter that is severely under-developed relative to its outline depth target (e.g., < 50% of target words when evidence exists in `notes/03_evidence_map.md`) as `[HIGH]` so the writer expands it with additional `search_evidence` queries and tables.
9. **Disclosure coverage:** `check_regulatory_coverage(sector)` gives candidates, not requirements, and cannot certify compliance. Add a topic only if evidence exists. Otherwise it stays a gap line.
10. **Invented content:** no unsourced quotes, awards, counts or statistics. Gap lines are used exactly as "Not disclosed in the sources reviewed / Not provided by management".

## Report format in `notes/04_review.md`
```
## 05_people_and_culture   PASS | FIX
- [HIGH] para 2 repeats source wording (p.12) -> rewrite
- [MED] headcount 600,000 here, 601,546 in 01_profile -> align to ledger
- [LOW] heading "Outlook" is empty -> remove
```
Severity: HIGH = wrong or copied or invented content; MED = inconsistency or missing source; LOW = style.

## Fix loop
Send each HIGH and MED finding to the writer that owns the chapter (`section_writer` or `financial_analyst`) with the finding text. They fix, re-save and re-check. Maximum two rounds per chapter. After that keep the best version and list the remaining issue in the final message. Do not loop, to save quota.

## Final checks (Phase 6)
1. `make_charts(include=True)`. A chart needs at least two real data points, so none may be produced.
2. `assemble_report(section_files=[], include_facts_appendix=True)`. It reads every file in `drafts/`.
3. Confirm `<company>_<fy>.md`, `.docx` and `.pdf` exist in the run folder. The PDF has a table of contents with page numbers. The DOCX has a Word table-of-contents field (right-click it and choose "Update Field").
4. `PAGE_LIMIT_EXCEEDED`: remove repetition and verbose passages, then assemble again.
5. Send the final message described in `annual-report-workflow`.