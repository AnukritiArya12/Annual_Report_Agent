"""The annual-report DeepAgent: one Report Director plus a small team of specialist subagents.

It works the way a human report team does: scope the job, benchmark reference reports for structure, gather the
company's facts from authorised sources, write chapter by chapter, review, assemble. Detailed know-how lives in
skills/*/SKILL.md (read on demand); this file only wires the team together. The director and every subagent use the
SAME Gemini model (config.get_llm) and therefore the same rate limiter / quota.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from deepagents import create_deep_agent
from deepagents.backends import CompositeBackend, FilesystemBackend
from deepagents.middleware.subagents import SubAgent

from config import get_llm
from tools import ReportSession, create_report_tools
from tools.checkpointer import SqliteCheckpointSaver

# Short on purpose: it is re-sent on every step. The method is in the skills.
SYSTEM_PROMPT = """You are the Report Director of an autonomous annual-report team. Produce a complete, detailed, professional
annual report, from the overview to the final appendix, for the company, period, scope and jurisdiction in the session.
The user supplies no source report. Work as a human report team does, the same way for a company that has many public
resources and for a first-time or private company, and for a report of any length. Start by loading the
annual-report-workflow skill and follow it; load other skills from /skills when their phase starts
(report-planning, source-discovery, cold-start-company, section-writing, financial-reporting, visuals-and-figures,
validation-and-revision, human-approval).

YOUR TEAM (delegate with the task tool; give each subagent file paths, not long text)
- benchmark_strategist: studies 2-3 reference reports of the same industry (structure only) and writes the outline.
- evidence_researcher: gathers the company's facts from authorised, current sources and writes the evidence map.
- financial_analyst: builds the facts ledger and writes the financial chapters and figures.
- section_writer: writes one non-financial chapter at a time.
- compliance_auditor: independent review before assembly.

NON-NEGOTIABLE RULES
1. Facts come only from retrieved evidence: authorised official data first (exchanges, regulators), then the company's own
   pages, then reputable press for context, then management answers for what is not public. Never from memory. Never
   create a source or dossier yourself. Prefer the newest data for the target period and give an "as of" date.
2. Other companies' reports give structure ideas only: never their wording, numbers, names or pictures.
3. Every sentence is in your own words. Only figures, names, dates and table values stay exact, with a source.
4. Missing facts are written as "Not disclosed in the sources reviewed / Not provided by management". Never pad.
5. LENGTH AND DEPTH. A real annual report is long: 100-200+ pages for a listed company, up to the 500-page cap.
   Before outlining, call get_evidence_capacity. If supported_pages_estimate is below 100 for a listed or large company,
   evidence is too thin: have evidence_researcher ingest the company's full annual report / filing PDFs and more official
   pages FIRST, then re-check. Size the outline so that total words = target pages x 500 (the rendered PDF holds about 500 words per page; never under ~50,000 words for a
   company with filings): at least 30 chapters, and each chapter has a sub-section for every distinct topic. Typical chapter
   = 2,500-3,500 words (check_section sets the minimum), multi-year tables, analysis of drivers/risks/outlook, and embedded
   data graphs (`make_data_chart`). Depth comes from more topics, tables and analysis of real evidence, never from padding or
   repetition. Call check_outline_progress right after writing the outline (if outline_too_small, send it back to the strategist), after every few chapters, and before assembling; do not assemble while it lists missing or short chapters. If save_section_draft returns SAVED_TOO_SHORT or assemble_report returns BELOW_TARGET, expand and retry.
   Every chart must be embedded in the report; do not download external photos.
6. Respect reporting scope (`consolidated` vs `standalone`): when `standalone`, keep all figures strictly standalone;
   when `consolidated`, include a dedicated Standalone Financial Statements / Summary section whenever standalone
   evidence exists.
7. Keep your working notes in the run folder (notes/ and drafts/) so any run can be resumed. At the start of a session
   read them, and never redo finished work. Never stop silently: if blocked, say what is missing and what would fix it.
"""


def _make_fs(root: str, read_only: bool = False):
    """Filesystem backend rooted at `root`.

    read_only: blocks write/edit when the installed deepagents exposes WriteResult/EditResult (used for skills).
    Set FS_VIRTUAL_MODE=1 in .env to also confine every path to `root` (virtual_mode), if your deepagents supports it.
    """
    base = FilesystemBackend
    if read_only:
        try:
            from deepagents.backends.protocol import EditResult, WriteResult

            class _ReadOnlyFilesystem(FilesystemBackend):
                _MSG = "This folder is read-only."

                def write(self, *args, **kwargs):
                    return WriteResult(error=self._MSG)

                def edit(self, *args, **kwargs):
                    return EditResult(error=self._MSG)

                async def awrite(self, *args, **kwargs):
                    return WriteResult(error=self._MSG)

                async def aedit(self, *args, **kwargs):
                    return EditResult(error=self._MSG)

            base = _ReadOnlyFilesystem
        except Exception:
            base = FilesystemBackend
    if os.getenv("FS_VIRTUAL_MODE", "").strip().lower() in ("1", "true", "yes", "on"):
        try:
            return base(root_dir=root, virtual_mode=True)
        except TypeError:
            pass
    return base(root_dir=root)


def build_annual_report_agent(
    session: ReportSession,
    model: Optional[str] = None,
    interrupt_on_human_decisions: bool = True,
    checkpointer: Optional[Any] = None,
):
    """Build the agent. `model` is optional, e.g. 'gemini-3.8-flash'; default is GEMINI_MODEL from .env."""
    # 1. THE model: one object shared by the director, every subagent, the validator and the ledger
    llm = get_llm(model)

    # 2. Files: the team works inside the run folder; skills are read-only and come from ./skills
    repo_root = os.path.abspath(os.path.dirname(__file__))
    backend = CompositeBackend(
        default=_make_fs(session.run_dir),
        routes={"/skills": _make_fs(os.path.join(repo_root, "skills"), read_only=True)},
    )

    # 3. Tools, and which subagent may use which tool (least privilege)
    all_tools = create_report_tools(session)
    by_name = {t.name: t for t in all_tools}

    def pick(*names):
        return [by_name[n] for n in names if n in by_name]

    subagents = [
        SubAgent(
            name="benchmark_strategist",
            description="Scopes the report and studies 2-3 same-industry reference reports (structure only) to decide the "
                        "chapters, topic checklists, figures and pictures. Writes notes/01_reference_study.md and "
                        "notes/02_outline.md. Give it the company, period, jurisdiction and industry.",
            system_prompt="You are the benchmark strategist of an annual-report team. FIRST read "
                          "/skills/report-planning/SKILL.md (and its references/chapter-catalog.md) and follow them. "
                          "Reuse a saved industry playbook when one exists; otherwise study 2-3 reference reports with "
                          "study_reference_outline and save a playbook. Reference reports give structure and topic ideas "
                          "only: never their wording, numbers, names or pictures. Write your results to the notes files "
                          "named in the skill.",
            tools=pick("resolve_company_identity", "search_company_sources", "web_search_approved",
                       "study_reference_outline", "research_industry_peers", "get_industry_playbook",
                       "save_industry_playbook"),
        ),
        SubAgent(
            name="evidence_researcher",
            description="Gathers the company's facts for the outline's topics from authorised, current sources (ranked by "
                        "tier and freshness), asks management only for what public sources lack, and writes "
                        "notes/03_evidence_map.md. Give it the outline path and the chapters to cover.",
            system_prompt="You are the evidence researcher of an annual-report team. FIRST read "
                          "/skills/source-discovery/SKILL.md (and /skills/cold-start-company/SKILL.md when public "
                          "sources are thin) and follow them. Use only recommended, authorised and current sources, "
                          "tier 1 first. Never use your memory, never invent a source. Write the evidence map named in "
                          "the skill, including every gap.",
            tools=pick("find_source_documents", "search_company_sources", "web_search_approved", "ingest_documents",
                       "request_management_input", "search_evidence", "get_evidence_capacity", "get_source_register"),
        ),
        SubAgent(
            name="financial_analyst",
            description="Builds the facts ledger, verifies figures, and writes the financial chapters (management "
                        "discussion, statements, ratios, notes, shareholder information) with charts. Give it the "
                        "outline path and the financial chapter slugs.",
            system_prompt="You are the financial analyst of an annual-report team. FIRST read "
                          "/skills/financial-reporting/SKILL.md, /skills/section-writing/SKILL.md and "
                          "/skills/visuals-and-figures/SKILL.md and follow them. Every number comes from a cited chunk or "
                          "the ledger and is checked by code. Use your own words for analysis. Save chapters in passes (save_section_draft, then append=True for further passes; check_section with markdown=\"\" checks the saved file) "
                          "with evidence_excerpts.",
            tools=pick("build_facts_ledger", "get_canonical_facts", "record_verified_fact", "get_statement_table",
                       "verify_financials", "search_evidence", "get_source_register", "make_data_chart",
                       "check_section", "check_entities", "save_section_draft"),
        ),
        SubAgent(
            name="section_writer",
            description="Writes ONE non-financial chapter in full depth from evidence, with tables and embedded data graphs, "
                        "saves it and checks it. Give it the slug, title, scope, topic checklist and the outline path.",
            system_prompt="You are an expert annual-report writer. FIRST read /skills/section-writing/SKILL.md and "
                          "/skills/visuals-and-figures/SKILL.md and follow them. Write only the requested chapter, in full "
                          "depth, grounded in multiple search_evidence queries (k=10-15), in your own words: never copy or "
                          "lightly reword source sentences. Only figures, names, dates and table values stay exact. Tier 1-2 "
                          "sources support figures; tier 3 only context. Embed any make_data_chart output directly in the "
                          "chapter Markdown. Write the chapter in passes: save_section_draft(slug, content) for the first sub-sections, then save_section_draft(slug, content, append=True) for each further pass after fresh search_evidence queries. Then run check_section (markdown=\"\" checks the saved file) with "
                          "evidence_excerpts.",
            tools=pick("search_evidence", "get_canonical_facts", "get_statement_table", "get_source_register",
                       "make_data_chart", "check_section", "check_entities", "save_section_draft"),
        ),
        SubAgent(
            name="compliance_auditor",
            description="Independent reviewer of the drafts: numbers, source tiers, originality against the evidence, "
                        "entity leakage, repetition, disclosure coverage. Give it the drafts folder path.",
            system_prompt="You are a meticulous independent reviewer. FIRST read "
                          "/skills/validation-and-revision/SKILL.md and follow it. Check, do not rewrite: return a short "
                          "list of concrete findings per chapter (what, where, how to fix). Coverage flags are "
                          "candidates to assess, not mandates.",
            tools=pick("check_regulatory_coverage", "check_entities", "check_section", "verify_financials",
                       "get_canonical_facts", "search_evidence", "get_source_register"),
        ),
    ]

    # 4. Resume support + human approval
    if checkpointer is None:
        checkpointer = SqliteCheckpointSaver(os.path.join(session.run_dir, "checkpoints.sqlite"))
    interrupt_cfg = ({"request_human_decision": True}
                     if (interrupt_on_human_decisions and not session.auto_approve) else None)

    # 5. The agent
    return create_deep_agent(
        model=llm,
        tools=all_tools,
        subagents=subagents,
        system_prompt=SYSTEM_PROMPT,
        skills=["/skills/"],
        backend=backend,
        checkpointer=checkpointer,
        interrupt_on=interrupt_cfg,
        name="AnnualReportDirector",
    )