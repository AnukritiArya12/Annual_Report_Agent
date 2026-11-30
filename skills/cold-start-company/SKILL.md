---
name: cold-start-company
description: How to get information that only the company can supply, for a first-time or private company or for topics public sources do not cover, by asking management in batched, specific questions and recording the answers as unverified. Use when source discovery marks topics GAP or finds no usable filings.
---

# Management Input (first-time companies and non-public topics)

A human team asks the company's departments for data it cannot find publicly. Do the same, sparingly, and never fill gaps yourself.

## Rules
- Use `request_management_input(question, respondent_role, report_topics, why_needed)`. The run pauses for a human answer.
- **Never create a dossier or write facts into the evidence from your own knowledge.** Only the user's files (read them with `search_evidence`) and management answers count.
- Ask only for topics the public sources do not cover. Check `notes/03_evidence_map.md` first.
- **Batch.** One question per respondent role, with a short numbered list of items. At most 5 questions in a run unless the user asks for more. Each item must be specific and material ("legal name, date and place of incorporation, founders").
- Answers are indexed as management-provided, not independently verified. The ledger marks them UNVERIFIED. In the report say that these figures are unaudited and not independently verified, and tag them `[Management-Provided]`.
- Do NOT use `record_verified_fact` for management answers.
- If the answer is empty or the human cannot be reached, write the gap line and continue. Do not stall.

## What to ask (only what is missing)
1. **Profile and genesis:** legal name, incorporation date and place, founders, registered office, mission, ownership.
2. **Operations:** products and services, segments, customers, markets, milestones, facilities.
3. **People:** headcount, key hires, culture, training.
4. **Financials:** revenue, major expenses, profit or loss, cash, funding raised, currency and exact figures.
5. **Governance:** directors, key officers, advisors, auditor, committees.
6. **Risks, sustainability and outlook:** main risks and mitigations, environmental and community activity, next-period plans.

## First-year conventions
- Prior-period columns read `N/A (First Year of Operations)`. Show no growth percentages.
- Chapters usually cover: genesis and vision, product and operations, leadership, risks and runway, financial position, milestones.

## After the answers
Call `build_facts_ledger(force=True)`, then update `notes/03_evidence_map.md` (GAP becomes COVERED, tier 2 management-provided). Return at most 150 words plus the file path.