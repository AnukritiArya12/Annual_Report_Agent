"""Chart generation, report assembly, and human approval tools."""

from __future__ import annotations

import json
import os
import math
from typing import Dict, List, Optional
from langchain_core.tools import BaseTool, tool

from assembler import ReportAssembler
from charts import generate_all_report_charts
from tools.session import ReportSession
from utils import slug


def build_output_tools(session: ReportSession) -> List[BaseTool]:
    """Create chart generation, report assembly, and HITL decision tools bound to `session`."""

    @tool
    def save_section_draft(slug: str, content: str, append: bool = False) -> str:
        """Save a drafted report section in Markdown to drafts/<slug>.md and register it.

        Args:
            slug: Short lowercase filename slug without .md (e.g. '01_corporate_profile', '02_strategic_review', '03_governance', '04_financial_performance')
            content: Section text in Markdown starting with ## Heading. The `*Sources: ...*` line goes at the END of the last pass only.
            append: False = create/overwrite the chapter. True = add this text after the chapter already saved. Write a long
                chapter in passes of 2-3 sub-sections (fresh search_evidence queries before each pass) with append=True.
        """
        import re
        clean_slug = re.sub(r"[^a-z0-9_]+", "_", (slug or "").lower()).strip("_")
        if not clean_slug:
            clean_slug = "section"
        drafts_dir = os.path.join(session.run_dir, "drafts")
        os.makedirs(drafts_dir, exist_ok=True)
        file_path = os.path.join(drafts_dir, f"{clean_slug}.md")
        if append and os.path.exists(file_path):
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read().rstrip() + "\n\n" + content.strip()
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content.strip() + "\n")
        words = len(content.split())
        session.completed_sections[clean_slug] = content.strip()
        from tools.validation_tools import section_min_words
        need = section_min_words(session, clean_slug)
        too_short = words < need
        return json.dumps({
            "status": "SAVED_TOO_SHORT" if too_short else "SAVED",
            "slug": clean_slug,
            "path": file_path,
            "word_count": words,
            "minimum_words": need,
            "next_step": (f"Chapter is {need - words} words below the minimum. Run more search_evidence queries (k=12-15), "
                          "add a sub-section for every distinct topic, multi-year tables and analysis, then save_section_draft "
                          "again with the expanded chapter.") if too_short else "",
        }, indent=2)

    @tool
    def check_outline_progress() -> str:
        """Compare notes/02_outline.md with drafts/: which planned chapters are missing, which are too short, total words and pages.

        Call it right after the outline is written (is the outline big enough?), after every few chapters, and before
        assemble_report. Keep drafting until `missing` and `short` are empty and est_pages reaches target_pages.
        """
        from tools.validation_tools import outline_status
        st = outline_status(session)
        steps = []
        if not st["outline_found"]:
            steps.append("notes/02_outline.md has no '## NN_slug - Title' chapter headings: rewrite it in the format of the report-planning skill.")
        if st["outline_too_small"]:
            steps.append(f"Outline has only {st['planned_count']} chapters but {st['total_chunks']} evidence chunks are indexed: split segments, "
                         "governance, risk, ESG, MD&A, statements, notes to accounts, auditor report and shareholder information into "
                         "dedicated chapters (22+ for a company with filings).")
        if st["missing"]:
            steps.append("Write the missing chapters (one task per chapter).")
        if st["short"]:
            steps.append("Expand the short chapters: fresh search_evidence queries, then save_section_draft(..., append=True).")
        if st["est_pages"] < st["target_pages"] and not steps:
            steps.append("All outline chapters exist but the report is still below target: add chapters/sub-sections for uncovered "
                         "topics that the evidence supports, or ingest more official sources.")
        st["next_steps"] = steps or ["Length and coverage are on target: proceed to review/assembly."]
        return json.dumps(st, indent=2)

    @tool
    def make_charts(include: bool = True) -> str:
        """Generate PNG financial trend charts from verified facts in the ledger.

        Charts are created ONLY when 2 or more authentic data points exist. Zero fabrication.
        """
        charts = generate_all_report_charts(session.ledger, session.storage, session.run_dir) if include else []
        return json.dumps({
            "charts_generated": len(charts),
            "charts": [
                {
                    "chart_id": c.chart_id,
                    "title": c.title,
                    "caption": c.caption,
                    "image_path": c.image_path,
                }
                for c in charts
            ],
        }, indent=2)

    @tool
    def assemble_report(
        section_files: List[str],
        report_title: str = "",
        include_charts: bool = True,
        include_facts_appendix: bool = False,
        include_company_profile: bool = True,
    ) -> str:
        """Compile drafted Markdown section files on disk into final Markdown, DOCX, and PDF reports.

        Compiles selected sections into Markdown, DOCX, and PDF. Optional profile, charts, and facts appendix are controlled by arguments. The final report is capped at 500 estimated pages.
        """
        co_slug = slug(session.company_name)
        fy_slug = slug(session.financial_year)
        base = f"{co_slug}_{fy_slug}"
        title = report_title or f"{session.company_name} - Annual Report {session.financial_year}"

        md_path = os.path.join(session.run_dir, f"{base}.md")
        docx_path = os.path.join(session.run_dir, f"{base}.docx")
        pdf_path = os.path.join(session.run_dir, f"{base}.pdf")

        lines = [
            f"# {title}",
            f"**Reporting Scope:** {session.reporting_scope}  |  **Jurisdiction:** {session.country or 'Global'}",
        ]

        if include_company_profile:
            profile_path = os.path.join(session.run_dir, "company_profile.md")
            if not os.path.exists(profile_path):
                profile_path = os.path.join(session.run_dir, "drafts", "company_profile.md")
            if os.path.exists(profile_path):
                with open(profile_path, "r", encoding="utf-8", errors="replace") as f:
                    profile = f.read().strip()
                if profile:
                    lines.extend(["\n---\n", profile])

        lines.extend(["\n---\n", "## Table of Contents"])

        drafts_dir = os.path.join(session.run_dir, "drafts")
        sections_body = []
        target_files = list(section_files) if section_files else []

        # If section_files is empty, auto-discover all drafts
        if not target_files and os.path.isdir(drafts_dir):
            target_files = sorted([
                f for f in os.listdir(drafts_dir)
                if f.endswith(".md") and not f.startswith("outline")
            ])

        for fpath in target_files:
            resolved = fpath if os.path.isabs(fpath) else os.path.join(session.run_dir, fpath)
            if not os.path.exists(resolved):
                cand = os.path.join(drafts_dir, os.path.basename(fpath))
                if os.path.exists(cand):
                    resolved = cand
                else:
                    continue
            with open(resolved, "r", encoding="utf-8", errors="replace") as f:
                txt = f.read().strip()
            if not txt:
                continue
            first_h = next((l.lstrip("#").strip() for l in txt.splitlines() if l.startswith("#")), os.path.basename(fpath))
            lines.append(f"- {first_h}")
            sections_body.append(txt)

        # Fallback if no files matched: grab any drafts in drafts directory
        if not sections_body and os.path.isdir(drafts_dir):
            for fname in sorted(os.listdir(drafts_dir)):
                if fname.endswith(".md") and not fname.startswith("outline"):
                    fp = os.path.join(drafts_dir, fname)
                    with open(fp, "r", encoding="utf-8", errors="replace") as f:
                        txt = f.read().strip()
                    if txt:
                        first_h = next((l.lstrip("#").strip() for l in txt.splitlines() if l.startswith("#")), fname)
                        lines.append(f"- {first_h}")
                        sections_body.append(txt)

        charts = generate_all_report_charts(session.ledger, session.storage, session.run_dir) if include_charts else []
        # Also detect any make_data_chart PNGs (fig_*.png) that were generated but not yet embedded in any section
        combined_sections_text = "\n".join(sections_body)
        orphan_figs = []
        if include_charts and os.path.isdir(session.run_dir):
            for fname in sorted(os.listdir(session.run_dir)):
                if fname.startswith("fig_") and fname.lower().endswith(".png") and fname not in combined_sections_text:
                    orphan_figs.append(fname)

        if charts or orphan_figs:
            lines.append("- Visual Analytics & Charts")
        facts = session.ledger.get_all_facts() if include_facts_appendix else []
        if facts:
            lines.append("- Canonical Facts Ledger Appendix")
        lines.append("\n---\n")

        for sec in sections_body:
            lines.append(sec)
            lines.append("\n---\n")

        if charts or orphan_figs:
            lines.append("## Visual Analytics & Charts\n")
            for ch in charts:
                image_name = os.path.basename(ch.image_path)
                lines.append(f"### {ch.title}\n")
                if os.path.exists(ch.image_path):
                    lines.append(f"![{ch.title}]({image_name})\n")
                lines.append(f"*{ch.caption}*\n")
                if getattr(ch, "source_line", ""):
                    lines.append(f"*{ch.source_line}*\n")
            for fname in orphan_figs:
                nice_title = fname[4:-4].replace("_", " ").title()
                lines.append(f"### {nice_title}\n")
                lines.append(f"![{nice_title}]({fname})\n")

        if facts:
            lines.append("## Canonical Facts Ledger Appendix\n")
            lines.append("| Metric | Value | Period | Source | Status |")
            lines.append("| :--- | :--- | :--- | :--- | :--- |")
            for f in facts:
                st = f.status.value if hasattr(f.status, "value") else str(f.status)
                lines.append(f"| {f.key} | {f.value} | {f.period} | {f.source_doc_id} | {st} |")
            lines.append("")

        # Early text-only estimate; actual PDF pages are checked after export.
        from config import settings
        report_text = "\n".join(lines + sections_body)
        words = len(report_text.split())
        estimated_pages = max(1, math.ceil(words / max(1, settings.WORDS_PER_PAGE)))
        max_pages = min(500, max(1, int(settings.MAX_PAGES)))

        with open(md_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        assembler = ReportAssembler()
        out_files = {"markdown": md_path}
        try:
            assembler.export_docx(md_path, docx_path, title)
            out_files["docx"] = docx_path
        except Exception as e:
            out_files["docx_error"] = str(e)
        try:
            assembler.export_pdf(md_path, pdf_path, title)
            from knowledge import parse_pdf
            _, _, actual_pages = parse_pdf(pdf_path)
            if actual_pages > max_pages:
                if os.path.exists(pdf_path):
                    os.remove(pdf_path)
                out_files["pdf_error"] = (
                    f"Rendered report is {actual_pages} pages; maximum is {max_pages}. "
                    "Reduce nonessential repetition/detail while preserving material coverage, then assemble again."
                )
            else:
                out_files["pdf"] = pdf_path
                out_files["actual_pages"] = actual_pages
        except Exception as e:
            out_files["pdf_error"] = str(e)

        page_limit_exceeded = "actual_pages" not in out_files and "maximum is" in out_files.get("pdf_error", "")
        final_status = "PAGE_LIMIT_EXCEEDED" if page_limit_exceeded else "ASSEMBLED"

        # Minimum-length gate: ask the Director to expand (max 2 times per run, so it can never loop forever)
        got_pages = out_files.get("actual_pages") or estimated_pages
        min_pages = min(max_pages, max(0, int(getattr(settings, "MIN_REPORT_PAGES", 100))))
        expansion = {}
        if final_status == "ASSEMBLED" and got_pages < min_pages and getattr(session, "_short_assemblies", 0) < 2:
            session._short_assemblies = getattr(session, "_short_assemblies", 0) + 1
            final_status = "BELOW_TARGET"
            import sqlite3
            ev_words = 0
            try:
                with sqlite3.connect(session.storage.db_path, timeout=30) as conn:
                    ev_words = sum(len((t or "").split()) for (t,) in conn.execute("SELECT text FROM chunks"))
            except Exception:
                pass
            supported = int(ev_words / max(1.0, settings.EVIDENCE_WORDS_RATIO * settings.MIN_EVIDENCE_WORDS_PER_PAGE))
            shortest = sorted(((len(t.split()), n) for n, t in session.completed_sections.items()))[:10]
            from tools.validation_tools import outline_status
            st = outline_status(session)
            expansion = {
                "outline_chapters_without_draft": st["missing"],
                "pages_now": got_pages,
                "target_pages": min_pages,
                "evidence_supports_about_pages": supported,
                "shortest_chapters": [{"slug": n, "words": w} for w, n in shortest],
                "what_to_do": (
                    ("Evidence is too thin for the target: delegate to evidence_researcher to ingest the company's full annual "
                     "report / filings PDFs (tier 1-2) and more official pages first. " if supported < min_pages else "")
                    + "Then delegate section_writer / financial_analyst to expand the shortest chapters and to add missing "
                      "chapters and sub-sections from the outline/chapter catalog (governance, risk, ESG, segments, notes to "
                      "accounts, shareholder information, five-year summary). Then call assemble_report again."),
            }
        session.update_manifest("report_assembled", {
            "status": final_status,
            "sections_included": len(sections_body),
            "estimated_pages": estimated_pages,
            "files": out_files,
        })

        return json.dumps({
            "status": final_status,
            "sections_included": len(sections_body),
            "estimated_pages": estimated_pages,
            "files": out_files,
            "expansion_needed": expansion,
        }, indent=2)

    @tool
    def request_human_decision(
        decision_key: str,
        question: str,
        options: Optional[List[str]] = None,
        approve_domain: str = "",
        reject_domain: str = "",
        reject_source: str = "",
        approve_names: Optional[List[str]] = None,
        exclude_names: Optional[List[str]] = None,
        modified_scope: str = "",
    ) -> str:
        """Ask the human for approval on a risky decision (identity, source domain, outline, flagged section, or publish).

        Persists approvals, rejections, and scope modifications in session state and run manifest.
        When executed under DeepAgents interrupt_on, execution pauses before this tool runs for human review.
        """
        # If already persisted in session, return cached decision without re-asking
        if decision_key in session.human_decisions:
            cached = session.human_decisions[decision_key]
            return json.dumps({
                "decision_key": decision_key,
                "status": "CACHED_DECISION",
                "decision": cached,
            }, indent=2)

        if approve_domain:
            session.approve_domain(approve_domain)
        if reject_domain:
            session.reject_domain(reject_domain)
        if reject_source:
            session.reject_source(reject_source)
        if approve_names:
            for n in approve_names:
                if n and n not in session.approved_names:
                    session.approved_names.append(n)
        if exclude_names:
            for n in exclude_names:
                if n and n not in session.excluded_names:
                    session.excluded_names.append(n)
        if modified_scope:
            session.reporting_scope = modified_scope

        is_approved = not bool(reject_domain or reject_source)
        decision_record = {
            "approved": is_approved,
            "question": question,
            "options": options or ["approve", "reject", "modify"],
            "approved_domain": approve_domain,
            "rejected_domain": reject_domain,
            "rejected_source": reject_source,
            "modified_scope": modified_scope,
        }
        session.human_decisions[decision_key] = decision_record
        session.save_decisions()
        session.update_manifest("human_decision", {
            "key": decision_key,
            "approved": is_approved,
            "approved_domain": approve_domain,
            "rejected_domain": reject_domain,
        })

        return json.dumps({
            "decision_key": decision_key,
            "status": "APPROVED" if is_approved else "REJECTED",
            "decision": decision_record,
        }, indent=2)

    @tool
    def make_data_chart(
        title: str,
        chart_type: str,
        labels: List[str],
        series: Dict[str, List[float]],
        unit: str,
        source_chunk_ids: List[str],
        caption: str = "",
    ) -> str:
        """Draw a graph (bar, barh, line or pie) from figures found in retrieved evidence; returns Markdown to embed.

        Every value must appear literally in one of the cited chunks (source_chunk_ids from search_evidence results),
        otherwise the chart is refused. Use the numbers exactly as the source states them, and name the unit.

        Args:
            title: Chart title, including unit and period.
            chart_type: 'bar' (grouped columns), 'barh' (ranked horizontal bars), 'line' (trend) or 'pie' (shares of a whole).
            labels: Category or period labels, 2-12 items.
            series: {"series name": [one value per label]}. Exactly one series for barh and pie; up to 4 otherwise.
            unit: Unit and currency of the values, for example 'INR crore'.
            source_chunk_ids: chunk_id values (from search_evidence) that contain the figures.
            caption: One sentence on what the chart shows.
        """
        import re
        import sqlite3
        from charts import number_in_text, render_data_chart

        ct = (chart_type or "").strip().lower()
        if ct not in ("bar", "barh", "line", "pie"):
            return json.dumps({"status": "REFUSED", "reason": "chart_type must be bar, barh, line or pie."})
        if not (2 <= len(labels) <= 12) or not series or len(series) > 4:
            return json.dumps({"status": "REFUSED", "reason": "Need 2-12 labels and 1-4 series."})
        if ct in ("barh", "pie") and len(series) != 1:
            return json.dumps({"status": "REFUSED", "reason": f"{ct} takes exactly one series."})
        for name, vals in series.items():
            if len(vals) != len(labels):
                return json.dumps({"status": "REFUSED", "reason": f"Series '{name}' needs {len(labels)} values."})
            if ct == "pie" and any(v <= 0 for v in vals):
                return json.dumps({"status": "REFUSED", "reason": "Pie charts need positive values."})
        texts, titles = [], []
        with sqlite3.connect(session.storage.db_path, timeout=30) as conn:
            for cid in source_chunk_ids or []:
                row = conn.execute("SELECT text, doc_title FROM chunks WHERE chunk_id = ?", (cid,)).fetchone()
                if row:
                    texts.append(row[0] or "")
                    titles.append(row[1] or "")
        if not texts:
            return json.dumps({"status": "REFUSED", "reason": "No cited chunk was found. Pass chunk_id values from search_evidence."})
        joined = "\n".join(texts)
        bad = [{"series": n, "label": labels[i], "value": v}
               for n, vals in series.items() for i, v in enumerate(vals) if not number_in_text(v, joined)]
        if bad:
            return json.dumps({"status": "REFUSED",
                               "reason": "These values do not appear in the cited chunks. Use the exact figures from the source.",
                               "unverified_values": bad})
        fname = f"fig_{slug(title)[:40]}.png"
        render_data_chart(ct, title, labels, series, unit, os.path.join(session.run_dir, fname))
        src = ", ".join(dict.fromkeys(t for t in titles if t)) or "company evidence"
        alt = re.sub(r"[\[\]()]", "", f"{title}. {caption} Source: {src}".strip())
        session.update_manifest("chart_created", {"file": fname, "chunks": list(source_chunk_ids)})
        return json.dumps({"status": "CREATED", "file": fname, "markdown": f"![{alt}]({fname})"}, indent=2)

    @tool
    def fetch_image(url: str, caption: str, credit: str = "") -> str:
        """Download ONE picture for the report from a permitted source; returns Markdown to embed.

        Allowed: pictures from the company's own website or an official regulator/exchange site (domain must be approved),
        and Wikimedia Commons pictures (upload.wikimedia.org/wikipedia/commons/..., JPEG/PNG; for a logo use the PNG
        thumbnail URL). Not allowed: any other site, search-engine thumbnails, social media, Wikipedia's local
        fair-use images. Use sparingly, only for pictures that matter: logo, headquarters, leadership, flagship
        products, facilities. At most 12 pictures per report.

        Args:
            url: Direct image URL.
            caption: What the picture shows (one sentence).
            credit: Optional credit line; a default is added from the source.
        """
        import re
        import requests
        from charts import process_image_bytes
        from config import settings
        from source_quality import image_policy

        u = (url or "").strip()
        if not u.lower().startswith(("http://", "https://")):
            return json.dumps({"status": "REFUSED", "reason": "Give a direct http(s) image URL."})
        allowed, note = image_policy(u, session.approved_names)
        if not allowed:
            return json.dumps({"status": "REFUSED", "reason": note})
        if not session.is_domain_approved(u):
            return json.dumps({"status": "REFUSED", "reason": "Domain not approved. Call request_human_decision first."})
        existing = [f for f in os.listdir(session.run_dir) if f.startswith("img_") and f.endswith(".jpg")]
        if len(existing) >= 12:
            return json.dumps({"status": "REFUSED", "reason": "Picture limit (12) reached."})
        try:
            r = requests.get(u, headers={"User-Agent": settings.SEC_USER_AGENT}, timeout=30, stream=True)
            r.raise_for_status()
            if not r.headers.get("content-type", "").lower().startswith("image/"):
                return json.dumps({"status": "REFUSED", "reason": "The URL did not return an image."})
            data, size = b"", 0
            for chunk in r.iter_content(chunk_size=1 << 16):
                size += len(chunk)
                if size > 8 * 1024 * 1024:
                    return json.dumps({"status": "REFUSED", "reason": "Image larger than 8 MB."})
                data += chunk
            base = os.path.join(session.run_dir, f"img_{len(existing) + 1:02d}_{slug(caption)[:30]}")
            path, dims = process_image_bytes(data, base)
        except Exception as e:
            return json.dumps({"status": "REFUSED", "reason": f"Could not use this image: {e}"})
        credit_line = (credit or note).strip()
        alt = re.sub(r"[\[\]()]", "", f"{caption}. {credit_line}")
        session.update_manifest("image_added", {"file": os.path.basename(path), "source": u, "credit": credit_line})
        return json.dumps({"status": "CREATED", "file": os.path.basename(path), "size": list(dims),
                           "markdown": f"![{alt}]({os.path.basename(path)})"}, indent=2)

    return [save_section_draft, check_outline_progress, make_charts, make_data_chart, fetch_image, assemble_report, request_human_decision]