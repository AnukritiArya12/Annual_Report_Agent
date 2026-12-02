"""Generic Investor Relations Portal Source Discovery Connector.

Discovers official annual reports and financial statements published directly on corporate IR portals.
Used across EU, Singapore, Japan, and generic jurisdictions.
"""

from __future__ import annotations

import re
from typing import List
from urllib.parse import urljoin

from connectors.base import CandidateDocument, SourceConnector
from source_quality import assess_source

_REPORT_HINTS = ("annual", "integrated", "report", "results", "10-k", "20-f", "brsr", "sustainab", "esg",
                 "financial-statement", "financial_statement", "governance")
_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")


def extract_report_pdf_links(html: str, base_url: str, target_year: str = "", limit: int = 8):
    """(url, link_text, year_match) for report-like PDF links on an investor page. Pure function (no network)."""
    from bs4 import BeautifulSoup
    out, seen = [], set()
    alt = f"{int(target_year) - 1}-{target_year[-2:]}" if target_year.isdigit() else ""   # e.g. 2024-25
    for a in BeautifulSoup(html or "", "html.parser").find_all("a", href=True):
        url = urljoin(base_url, a["href"].strip())
        low = url.lower().split("?")[0]
        text = a.get_text(" ", strip=True)
        if not low.endswith(".pdf") or url in seen:
            continue
        if not any(h in (low + " " + text.lower()) for h in _REPORT_HINTS):
            continue
        seen.add(url)
        blob = url + " " + text
        out.append((url, text, bool((target_year and target_year in blob) or (alt and alt in blob))))
    out.sort(key=lambda t: not t[2])          # target-year links first
    return out[:limit]


class InvestorRelationsCrawlerConnector(SourceConnector):
    """Discovers official annual reports directly from corporate investor relations portals."""

    def search(self, company: str, fy: str) -> List[CandidateDocument]:
        """Crawl and discover corporate annual report PDFs from company IR pages."""
        candidates: List[CandidateDocument] = []
        try:
            m_year = re.search(r"\b(20\d\d)\b", fy)
            target_year = m_year.group(1) if m_year else ""
            fy_range = f"{int(target_year) - 1}-{target_year[-2:]}" if target_year else ""

            queries = [
                f'"{company}" "annual report" {fy_range or target_year} filetype:pdf',
                f'"{company}" "integrated annual report" {fy_range or target_year} filetype:pdf',
                f'"{company}" "investor relations" annual report filetype:pdf',
                f'{company} annual report {target_year} investor relations',
                f'{company} BRSR OR sustainability report {fy_range or target_year} pdf',
            ]

            seen_urls = set()
            crawled = 0
            for q in queries:
                hits = self.tools.web_search(q, max_results=5) if self.tools else []
                for h in hits:
                    url = h.get("href", "")
                    title = h.get("title", "")
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)

                    is_pdf = url.lower().split("?")[0].endswith(".pdf")
                    has_annual = any(w in (url + " " + title).lower() for w in ("annual", "report", "integrated", "results"))

                    # Company-owned / official investor page (not a PDF): open it and collect its report PDFs
                    if (not is_pdf and crawled < 3 and self.tools is not None
                            and assess_source(url, title, h.get("body", ""), [company], fy)["tier"] <= 2):
                        crawled += 1
                        try:
                            import requests
                            r = requests.get(url, headers={"User-Agent": _UA}, timeout=15)
                            if r.ok and "html" in r.headers.get("content-type", "").lower():
                                for pdf_url, link_text, ym in extract_report_pdf_links(r.text, url, target_year):
                                    if pdf_url in seen_urls:
                                        continue
                                    seen_urls.add(pdf_url)
                                    candidates.append(CandidateDocument(
                                        url=pdf_url,
                                        title=link_text or f"{company} report ({pdf_url.rsplit('/', 1)[-1]})",
                                        period=target_year or fy,
                                        confidence=0.80 if ym else 0.60,
                                        source_name="Investor Relations Portal (crawled)",
                                        raw_data={"found_on": url},
                                    ))
                        except Exception:
                            pass
                        continue

                    if is_pdf and has_annual:
                        matches_year = bool(target_year and target_year in (url + " " + title))
                        conf = 0.85 if matches_year else 0.65
                        candidates.append(CandidateDocument(
                            url=url,
                            title=title or f"{company} Annual Report",
                            period=target_year or fy,
                            confidence=conf,
                            source_name="Investor Relations Portal",
                            raw_data={"snippet": h.get("body", "")}
                        ))

            return candidates[:10]
        except Exception:
            return []