---
name: annual-report-workflow
description: Master project plan for producing a complete annual report for any company and period, whether it has many public resources or none. Covers the team roles, the phases with gates, the working files, resume rules and the final message. Use at the start of every run, after every resume, and whenever unsure what to do next.
---

# Annual Report Workflow

A human report team does not start by writing. It scopes the job, looks at a few similar companies' reports to decide the structure, plans each chapter, collects the data, writes, reviews and assembles. This team does the same.

## Human team -> this team

| Human step | Here |
|---|---|
| Scope the job: entity, period, framework, audience | Director writes `notes/00_brief.md` |
| Study a few reports of similar companies to decide structure | `benchmark_strategist` |
| Plan chapters, what each contains, data and visuals needed | `notes/02_outline.md` |
| Collect data from public sources and company departments | `evidence_researcher` (+ management questions) |
| Finance prepares the numbers | `financial_analyst` |
| Authors write the chapters | `section_writer` (one call per chapter) |
| Fact-check, compliance and originality review | `compliance_auditor` |
| Design, assemble, proof | Director: `make_charts`, `assemble_report` |

## Working folder (the project binder)
`notes/00_brief.md`, `notes/01_reference_study.md`, `notes/02_outline.md`, `notes/03_evidence_map.md`, `notes/04_review.md`, `drafts/NN_slug.md` (one per chapter). Every session starts by listing `notes/` and `drafts/`. Resume from the first gate that is not met. Never redo finished work.

## Phases and gates
**Phase 0 - Brief and resume.** Write `notes/00_brief.md`: legal name, country, period, scope (consolidated or standalone), industry, first-year or not, governing framework, audience (general stakeholders). If the identity is unclear call `resolve_company_identity`. Gate: brief exists.

**Phase 1 - Benchmark and outline.** `task(benchmark_strategist)`. It studies 2-3 same-industry reference reports (structure only) and writes `notes/01_reference_study.md` and `notes/02_outline.md` (see `report-planning`). Gate: the outline lists every chapter with topics, data needs, planned figures and a depth target.

**Phase 2 - Evidence.** `task(evidence_researcher)` for 3-5 chapters at a time (keeps context small). It follows `source-discovery` and writes `notes/03_evidence_map.md`. Gate: every topic is marked covered (with tier-1/2 sources), thin, or gap. For gaps the company alone can fill, ask management in one batch (see `cold-start-company`).

**Phase 3 - Financial base.** `task(financial_analyst)` builds the ledger (`build_facts_ledger(force=True)`) and checks conflicts and missing keys. Gate: ledger built, conflicts explained or disclosed.

**Phase 4 - Drafting.** One `task` per chapter. Financial chapters go to `financial_analyst`, all others to `section_writer`. Each task prompt gives: slug, title, topic checklist, outline path, evidence-map path, planned figures. Each chapter is saved with `save_section_draft` and passes `check_section`, or its remaining issue is written down. Gate: every outline chapter has a draft.

**Phase 5 - Review.** `task(compliance_auditor)` on the drafts. Send fixes to the right writer. Maximum two rounds per chapter, then keep the best version and record the issue in `notes/04_review.md`. See `validation-and-revision`.

**Phase 6 - Assemble.** `make_charts`, then `assemble_report(section_files=[], include_facts_appendix=True)`. Confirm the `.md`, `.docx` and `.pdf` exist and read the page count. If `PAGE_LIMIT_EXCEEDED`, remove repetition and assemble again.

## Rules for every phase
- **Facts only from retrieved evidence**, best authority and newest period first. Never from memory. Never create sources or dossiers.
- **Own words.** Reference reports give structure ideas only.
- **Depth follows the topics.** A small private company gets a shorter report than a listed group, but each chapter is complete for what exists. Never pad. 500 pages is a ceiling.
- **Quota discipline.** Pass file paths, not long text. Ask subagents to answer in at most 150 words plus file paths. Do not re-read finished drafts. Reuse saved playbooks. A run can stop at any time and be resumed.
- **Ask a human only as described in `human-approval`.**
- **Never stop silently.** If blocked, say what is missing and what would fix it.

## Final message
List: output files, number of chapters, page count, source-tier summary (how many tier 1, 2, 3 documents), topics marked "Not disclosed", and anything that still needs management or the user.