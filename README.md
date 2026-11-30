# Autonomous Annual Report Agent

An autonomous agent built on LangChain **DeepAgents** that produces a complete annual report for any company and fiscal year, from the overview to the final appendix, as Markdown, Word (.docx) and PDF.

It works the way a human report team does. Nobody gives it a report. It decides the structure by studying a few reports of similar companies, gathers the company's facts from authorised and current sources, writes every chapter in its own words, checks the numbers with code, and assembles the files. The same method covers a company with hundreds of public pages, a first-time company, and a private company.

---

## How a human team works, and how the agent does the same

| Human step | In the agent |
|---|---|
| Scope the job: entity, period, rules, audience | The Report Director writes `notes/00_brief.md` |
| Study 2-3 reports of similar companies to decide the structure | `benchmark_strategist` reads their headings only and writes `notes/02_outline.md` |
| Gather data from official sources, the company's site, company staff | `evidence_researcher` ranks sources by authority and date, asks management only for what is not public |
| Finance prepares the numbers | `financial_analyst`: facts ledger, statements, ratios, charts |
| Authors write chapters | `section_writer`, one chapter per call |
| Fact-check, originality and compliance review | `compliance_auditor` |
| Design, assemble, proof | Director: charts, pictures, `assemble_report` |

---

## Architecture

```
app.py / streamlit_app.py   CLI and web UI: approvals, management questions, resume loop
agent.py                    Report Director + 5 subagents (least-privilege tools), skills, file backends
skills/                     The playbooks the agent reads on demand (the foundation)
tools/                      What the agent can do (code owns facts)
source_quality.py           Source authority tiers, freshness, source register, picture policy
ledger.py, financial.py,    Deterministic facts, arithmetic checks, statements
  statements.py
charts.py, assembler.py     Charts and pictures, Markdown -> DOCX/PDF
jurisdictions.py            Built-in screening data: regimes and sector profiles
connectors/                 Official-source search: SEC, BSE/NSE, Companies House, investor sites
playbooks/                  Cross-run memory: saved industry structures (created on first use)
runs/<company>_<fy>/        One folder per report: evidence, notes, drafts, outputs
```

### The team (agent.py)
| Agent | Job | Main tools |
|---|---|---|
| Report Director | Plans, delegates, assembles, final check | all tools |
| `benchmark_strategist` | Scope, reference study, outline | `study_reference_outline`, `get_industry_playbook`, `save_industry_playbook`, `search_company_sources` |
| `evidence_researcher` | Facts per topic, evidence map | `find_source_documents`, `search_company_sources`, `ingest_documents`, `request_management_input` |
| `financial_analyst` | Ledger, financial chapters, graphs | `build_facts_ledger`, `get_statement_table`, `verify_financials`, `make_data_chart` |
| `section_writer` | One non-financial chapter | `search_evidence`, `make_data_chart`, `fetch_image`, `check_section`, `save_section_draft` |
| `compliance_auditor` | Independent review | `check_section`, `check_entities`, `verify_financials`, `search_evidence` |

### Skills (`skills/<name>/SKILL.md`)
| Skill | Content |
|---|---|
| `annual-report-workflow` | Master plan: roles, phases with gates, working files, resume, final message |
| `report-planning` (+ `references/chapter-catalog.md`) | Reference study, include/skip decisions, outline format, chapter catalog with industry and country notes |
| `source-discovery` | Source tiers, freshness, choosing among many pages, conflicts, evidence map |
| `cold-start-company` | Asking management for what only the company knows; first-year conventions |
| `section-writing` | Chapter anatomy, depth, own-words rule with example, source quality |
| `financial-reporting` | Ledger rules, statements, ratios, sector frameworks |
| `visuals-and-figures` | Which chart for which data, evidence rule for chart values, picture rules |
| `validation-and-revision` | Review checks, originality test, fix loop, final checks |
| `human-approval` | When to ask a human and when not to |

### Tools (`tools/`)
- **Discovery:** `resolve_company_identity`, `find_source_documents`, `search_company_sources` (ranked by tier and freshness), `web_search_approved`, `ingest_documents`, `request_management_input`, `research_industry_peers`, `study_reference_outline`, `get_source_register`, `get_industry_playbook`, `save_industry_playbook`
- **Retrieval:** `search_evidence` (hybrid keyword + vector), `get_evidence_capacity`
- **Financial:** `build_facts_ledger`, `get_canonical_facts`, `record_verified_fact`, `get_statement_table`, `verify_financials`
- **Validation:** `check_section`, `check_entities`, `check_regulatory_coverage`
- **Output:** `save_section_draft`, `make_charts`, `make_data_chart`, `fetch_image`, `assemble_report`, `request_human_decision`

### Memory
- **Within a run:** `notes/` (brief, reference study, outline, evidence map, review) and `drafts/`, plus `checkpoints.sqlite`. A resumed run reads them and continues.
- **Across runs:** `playbooks/<sector>.md`. After studying reference reports the agent saves the structure (never company facts), and the next company in that industry reuses it.

### File access
The agent works inside its run folder. `skills/` is mounted read-only where your `deepagents` version supports it, and each subagent only gets the tools it needs. Set `FS_VIRTUAL_MODE=1` to also confine paths to the run folder (needs a `deepagents` version that supports `virtual_mode`).

---

## What code enforces (not only prompts)

- **Source authority.** Every search result gets a tier (1 regulator/exchange/government, 2 company-owned, 3 reputable press or reference, 4 unverified) and a freshness label. Tier 4 cannot be ingested. Every ingested document is recorded in `source_register.json`, and `search_evidence` shows each chunk's tier.
- **Numbers.** The facts ledger extracts numbers by text matching and rejects any number whose digits are not in the cited chunk. `verify_financials` checks table sums and the accounting equations.
- **Charts.** `make_data_chart` refuses any value that does not appear in the cited evidence chunks.
- **Pictures.** `fetch_image` allows only the company's own site, official sources and Wikimedia Commons, on approved domains, and records the credit.
- **Reference reports.** `study_reference_outline` returns headings only. The document is never indexed, so none of its text, numbers or names can enter evidence.
- **No invented dossiers.** The agent cannot create a "dossier" from its own knowledge. Management facts come only from `request_management_input` answers or your files.
- **Entity guard, repetition check, prompt-injection filter** on web text.

## Limits

- It is as good as the sources it can reach. Missing facts are written as "Not disclosed in the sources reviewed / Not provided by management".
- Source tiers are rules of thumb (domain names and years in the text). They reduce weak sources but cannot prove a page is correct.
- `jurisdictions.py` covers seven regimes; other countries use the generic one. It is a screening aid. The agent does not certify legal compliance.
- Pictures from a company's website are still the company's property. The credit line is added, but confirm usage rights before you publish.
- Report length follows the topics and evidence, up to a hard cap of 500 pages.
- A full report makes many model requests. On a free tier, expect to resume over several days.

---

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env        # Windows: copy .env.example .env   then edit .env
python check_setup.py
```

Minimum `.env`:
```env
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-3.5-flash-lite
LLM_RPM=8
```
See `.env.example` for every setting (`TRUSTED_DOMAINS`, `MAX_PAGES`, `FS_VIRTUAL_MODE`, ...).

To check that the new tools are registered:
```bash
python -c "from tools import ReportSession, create_report_tools; import tempfile; s=ReportSession(run_dir=tempfile.mkdtemp(), company_name='X', financial_year='FY 2025'); print(sorted(t.name for t in create_report_tools(s)))"
```

## Run

```bash
python app.py --company "TCS" --fy "FY 2025" --country "India" --run-dir runs/tcs_final --auto-approve
```

| Flag | Meaning | Default |
|---|---|---|
| `--company` (or positional) | Company name | required |
| `--fy` | Fiscal year, e.g. `"FY 2025"` | `FY 2024` |
| `--country` | Country / jurisdiction | inferred |
| `--scope` | `consolidated` or `standalone` | `consolidated` |
| `--industry` | Sector hint | inferred |
| `--first-year` | Inaugural-year company | off |
| `--model` | Gemini model name | `GEMINI_MODEL` |
| `--run-dir` | Run folder | `runs/<company>_<fy>` |
| `--auto-approve` | Approve domains automatically (no prompts) | off |
| `--resume` | Continue an interrupted run (same company, FY and run folder) | off |
| `--peer-report` | One reference report, **headings only**, for structure ideas | none |
| `--pdf`, `--dossier` | Optional: your own files about the company, ingested as evidence | none |
| `--api-key` | Gemini key override | none |
| `--pages` | Accepted but not used | none |

Web UI: `streamlit run streamlit_app.py`.

The user never has to supply a report. `--pdf`, `--dossier` and `--peer-report` are optional.

### Resume
Use the same command with `--resume` (and the same `--run-dir` if you set one). Finished chapters, the evidence index, the ledger, approvals and the plan are kept. For a clean start use a new `--run-dir`.

### Output
Everything is in the run folder:
`<company>_<fy>.md`, `.docx`, `.pdf`, `drafts/`, `notes/`, `evidence.db`, `source_register.json`, `approvals.json`, `run_manifest.json`, `checkpoints.sqlite`, `fig_*.png` (graphs), `img_*.jpg` (pictures).

The Word table of contents is a field: right-click it and choose "Update Field".

## Extending
- **New industry or country knowledge:** add to `jurisdictions.py` (data only), or just let the agent save a playbook.
- **New know-how:** add a `skills/<name>/SKILL.md` (`name` equals the folder name; the description says when to use it) and add the name to `SKILL_DIRS` in `check_setup.py`.
- **New trusted company domain:** `TRUSTED_DOMAINS` in `.env`.