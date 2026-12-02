"""Entity guard, duplication, and section validation tools."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List, Optional
from langchain_core.tools import BaseTool, tool

from config import settings
from financial import FinancialVerifier
from jurisdictions import get_jurisdiction, get_industry_benchmark
from tools.session import ReportSession
from utils import foreign_entities, shingle_set, word_count


def section_min_words(session: ReportSession, section_name: str) -> int:
    """Minimum words for one chapter, scaled by how much evidence is indexed (shared with save_section_draft)."""
    total_chunks = session.storage.total_chunks()
    sec_low = (section_name or "").lower()
    small = any(k in sec_low for k in ("front_matter", "00_", "glossary", "appendix"))
    if total_chunks == 0:
        return 30
    if total_chunks < 150:
        return 350 if small else 600
    if total_chunks < 500:
        return 600 if small else 1500
    if total_chunks < 1500:
        return 900 if small else 2500
    return 1200 if small else 3500


def outline_status(session: ReportSession) -> Dict[str, Any]:
    """Compare notes/02_outline.md with drafts/: planned vs written chapters, short chapters, total words and pages."""
    outline = os.path.join(session.run_dir, "notes", "02_outline.md")
    planned: List[str] = []
    if os.path.exists(outline):
        with open(outline, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r"^##\s+(\d{1,3}_[A-Za-z0-9_\-]+)", line.strip())
                if m:
                    planned.append(m.group(1).lower().replace("-", "_"))
    drafts_dir = os.path.join(session.run_dir, "drafts")
    words_by: Dict[str, int] = {}
    if os.path.isdir(drafts_dir):
        for fn in sorted(os.listdir(drafts_dir)):
            if fn.endswith(".md") and not fn.startswith("outline"):
                with open(os.path.join(drafts_dir, fn), encoding="utf-8", errors="replace") as f:
                    words_by[fn[:-3]] = word_count(f.read())

    def draft_for(slug: str) -> Optional[str]:
        if slug in words_by:
            return slug
        return next((d for d in words_by if d.startswith(slug) or slug.startswith(d)), None)

    missing = [s for s in planned if draft_for(s) is None]
    short = []
    for d, w in words_by.items():
        need = section_min_words(session, d)
        if w < need:
            short.append({"slug": d, "words": w, "minimum": need})
    total_words = sum(words_by.values())
    chunks = session.storage.total_chunks()
    wpp = max(1, int(getattr(settings, "WORDS_PER_PAGE", 500)))
    return {
        "outline_found": bool(planned),
        "planned_count": len(planned),
        "drafted_count": len(words_by),
        "missing": missing,
        "short": short,
        "total_words": total_words,
        "est_pages": round(total_words / wpp),
        "target_pages": int(getattr(settings, "MIN_REPORT_PAGES", 100)),
        "total_chunks": chunks,
        "outline_too_small": bool(planned) and chunks >= 250 and len(planned) < 22,
    }


def build_validation_tools(session: ReportSession) -> List[BaseTool]:
    """Create entity guard and section quality validation tools bound to `session`."""

    @tool
    def check_entities(markdown: str) -> str:
        """Detect any foreign, competitor, or unapproved organization names in a drafted section.

        Uses the confirmed company identity and human-approved allow/exclude lists.
        """
        flagged = foreign_entities(
            markdown,
            names=session.approved_names,
            excluded=session.excluded_names,
            statuses=session.entity_statuses,
            check_evidence=False,
        )
        return json.dumps({
            "is_clean": len(flagged) == 0,
            "flagged_count": len(flagged),
            "flagged_entities": [
                {"name": disp, "key": key, "reason": reason}
                for disp, key, reason in flagged
            ],
        }, indent=2)

    @tool
    def check_section(
        markdown: str,
        section_name: str,
        evidence_excerpts: Optional[List[str]] = None,
    ) -> str:
        """Validate a drafted section for ungrounded numbers, duplication across sections, blank cells, and ledger mismatches.

        If validation passes, registers this section's text so future sections are checked for repetition against it.
        Pass markdown="" to check the chapter already saved in drafts/<section_name>.md (no need to resend the whole text).
        """
        issues: List[str] = []
        body = (markdown or "").strip()
        if not body:   # empty markdown: check the chapter already saved in drafts/<section_name>.md
            _p = os.path.join(session.run_dir, "drafts", re.sub(r"[^a-z0-9_]+", "_", (section_name or "").lower()).strip("_") + ".md")
            if os.path.exists(_p):
                with open(_p, encoding="utf-8", errors="replace") as _f:
                    body = _f.read().strip()
        words = word_count(body)
        total_chunks = session.storage.total_chunks()
        sec_low = (section_name or "").lower()
        min_words = section_min_words(session, section_name)
        if total_chunks == 0:
            if not session.is_first_year:
                issues.append(
                    "Zero evidence chunks are indexed in evidence.db (total_chunks = 0). "
                    "Do not draft from memory: return to Phase 2, search using the company's full legal name, "
                    "and run ingest_documents on Tier 1-2 sources (or request_management_input) first."
                )

        if words < min_words:
            issues.append(
                f"Section '{section_name}' is too brief ({words} words vs minimum {min_words} words for "
                f"{total_chunks} indexed evidence chunks). Expand every sub-topic with additional search_evidence "
                "queries (k=12), detailed analytical prose, complete multi-year/segment Markdown tables, and granular disclosures."
            )

        # 1. Blank table cells
        for line in body.splitlines():
            s = line.strip()
            if s.startswith("|") and not re.match(r"^\|[\s:\-|]+\|$", s):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if any(c == "" for c in cells):
                    issues.append(f"Blank table cell found in row: {s[:80]}")
                    break

        # 2. Duplication / shingle overlap against earlier sections
        sh_new = shingle_set(body)
        if sh_new:
            dup_limit = getattr(settings, "MAX_SECTION_OVERLAP", 0.35)
            for prev_name, prev_text in session.completed_sections.items():
                if prev_name == section_name:
                    continue
                sh_old = shingle_set(prev_text)
                if sh_old:
                    overlap = len(sh_new & sh_old) / max(1, len(sh_new))
                    if overlap >= dup_limit:
                        issues.append(
                            f"High repetition ({overlap:.0%}) with earlier section '{prev_name}'. "
                            "Summarize instead of restating."
                        )

        # 3. Canonical ledger consistency
        facts = [
            f for f in session.ledger.get_all_facts()
            if f.numeric_value is not None and getattr(f.status, "value", str(f.status)) != "CONFLICTING"
        ]
        for fact in facts:
            term = fact.key.replace("_", " ").lower()
            for line in body.splitlines():
                if term in line.lower():
                    nums = [
                        float(n.replace(",", ""))
                        for n in re.findall(r"\b\d+(?:,\d+)*(?:\.\d+)?\b", line)
                        if len(n.replace(".", "").replace(",", "")) >= 2
                    ]
                    nums = [n for n in nums if not (1900 <= n <= 2100 and n.is_integer())]
                    if nums:
                        matches = any(
                            abs(n - fact.numeric_value) < 0.01 * (abs(fact.numeric_value) + 1e-5)
                            for n in nums
                        )
                        if not matches:
                            main_digits = re.sub(r"[^\d]", "", str(int(abs(fact.numeric_value))))
                            line_digits = re.sub(r"[^\d]", "", line)
                            if len(main_digits) >= 2 and main_digits not in line_digits:
                                issues.append(
                                    f"Ledger mismatch for {fact.key}: draft says '{line.strip()[:80]}' "
                                    f"vs canonical '{fact.value}' ({fact.period})."
                                )
                                break

        # 4. Arithmetic check
        fin_res = FinancialVerifier.audit_draft_financials(body, evidence_text=" ".join(evidence_excerpts or []))
        if not fin_res.is_valid:
            issues.extend(fin_res.errors)

        # 5. Entity check
        flagged = foreign_entities(
            body,
            names=session.approved_names,
            excluded=session.excluded_names,
            evidence_text=" ".join(evidence_excerpts or []),
            statuses=session.entity_statuses,
            check_evidence=bool(evidence_excerpts),
        )
        for disp, _, reason in flagged:
            issues.append(f"Entity guard flagged '{disp}': {reason}")

        warnings = list(fin_res.warnings)
        if total_chunks >= 200 and "|" in body and "![" not in body:
            warnings.append(
                f"Section '{section_name}' has data tables but no embedded chart. If 2+ comparable figures exist "
                "in cited chunks, call make_data_chart and embed the returned ![...](fig_...) line in this chapter."
            )

        passed = len(issues) == 0
        if passed:
            session.completed_sections[section_name] = body

        return json.dumps({
            "section": section_name,
            "status": "PASS" if passed else "FAIL",
            "word_count": words,
            "issues": issues,
            "warnings": warnings,
            "reconciled_items": fin_res.reconciled_items,
        }, indent=2)

    @tool
    def check_regulatory_coverage(sector: str = "") -> str:
        """Compare drafts with the local jurisdiction registry and optional sector guidance.

        Registry and industry matches are screening aids only. Verify applicability against
        authoritative rules before treating anything as mandatory or complete.
        """
        import glob
        juri = get_jurisdiction(session.country)
        sec_bm = get_industry_benchmark(sector)

        drafts_dir = os.path.join(session.run_dir, "drafts")
        draft_files = glob.glob(os.path.join(drafts_dir, "*.md")) if os.path.exists(drafts_dir) else []

        drafts_text: Dict[str, str] = {}
        for df in draft_files:
            try:
                with open(df, "r", encoding="utf-8", errors="replace") as f:
                    drafts_text[os.path.basename(df)] = f.read()
            except Exception:
                pass

        # Also consider sections registered in session
        for s_name, s_txt in session.completed_sections.items():
            if s_name not in drafts_text:
                drafts_text[s_name] = s_txt

        combined_text = "\n\n".join(drafts_text.values()).lower()

        met_sections: List[Dict[str, Any]] = []
        missing_sections: List[Dict[str, Any]] = []
        uncertain_sections: List[Dict[str, Any]] = []

        # 1. Statutory mandatory sections check
        for m in juri.mandatory_sections:
            title_clean = m.title.lower()
            toks = [t for t in re.findall(r"[a-z0-9]+", title_clean) if len(t) >= 4]
            matched_file = None
            for fname, ftxt in drafts_text.items():
                if any(t in fname.lower() or t in ftxt[:500].lower() for t in toks):
                    matched_file = fname
                    break

            if matched_file:
                wc = word_count(drafts_text[matched_file])
                if wc >= 100:
                    met_sections.append({"requirement": m.title, "type": "Statutory Mandate", "file": matched_file, "word_count": wc})
                else:
                    uncertain_sections.append({
                        "requirement": m.title,
                        "type": "Statutory Mandate",
                        "file": matched_file,
                        "issue": f"Drafted section is thin ({wc} words < 100 words requirement).",
                    })
            else:
                missing_sections.append({"requirement": m.title, "type": "Statutory Mandate", "purpose": m.purpose, "kind": m.kind})

        # 2. Industry guidance is advisory and never counted as a statutory requirement.
        industry_topics: List[Dict[str, Any]] = []
        for ch in sec_bm.recommended_chapters:
            ch_clean = ch.lower()
            toks = [t for t in re.findall(r"[a-z0-9]+", ch_clean) if len(t) >= 4]
            matched_file = None
            for fname, ftxt in drafts_text.items():
                if any(t in fname.lower() or t in ftxt[:500].lower() for t in toks):
                    matched_file = fname
                    break

            if matched_file:
                wc = word_count(drafts_text[matched_file])
                if wc >= 80:
                    industry_topics.append({"topic": ch, "status": "mentioned", "file": matched_file, "word_count": wc})
                else:
                    industry_topics.append({"topic": ch, "status": "briefly_mentioned", "file": matched_file, "word_count": wc})
            else:
                industry_topics.append({"topic": ch, "status": "not_found", "advisory": True})

        total_req = len(juri.mandatory_sections)
        cov_score = round(len(met_sections) / max(1, total_req), 2)

        return json.dumps({
            "jurisdiction": f"{juri.country_name} ({juri.regime_name})",
            "statute": juri.governing_statute,
            "industry_sector": sec_bm.sector_name,
            "registry_match_ratio": cov_score,
            "is_legal_compliance_certified": False,
            "review_note": "Local registry coverage is incomplete and matching is heuristic. Check authoritative rules for entity status, framework, period, and applicability. This tool cannot certify compliance.",
            "met_registry_matches_count": len(met_sections),
            "missing_registry_matches_count": len(missing_sections),
            "uncertain_count": len(uncertain_sections),
            "met_sample": met_sections[:8],
            "missing_sections": missing_sections[:8],
            "uncertain_sections": uncertain_sections,
            "industry_guidance_is_advisory": True,
            "industry_topics": industry_topics,
        }, indent=2)

    return [check_entities, check_section, check_regulatory_coverage]