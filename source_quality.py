"""Source authority and freshness scoring: decides which of many web pages may be used as evidence.

Deterministic (no LLM). Tier 1 = regulator / exchange / government. Tier 2 = company-owned or user-provided.
Tier 3 = reputable press or reference (background; numbers need a tier 1-2 source). Tier 4 = unverified (never evidence).
Also keeps a per-run source register (source_register.json) so writers can see the tier of every ingested document.
"""

from __future__ import annotations

import datetime
import json
import os
import re
from typing import Any, Dict, List, Optional, Sequence
from urllib.parse import urlparse

OFFICIAL_DOMAINS = {
    "sec.gov", "bseindia.com", "nseindia.com", "mca.gov.in", "sebi.gov.in", "rbi.org.in",
    "companieshouse.gov.uk", "company-information.service.gov.uk", "londonstockexchange.com",
    "nasdaq.com", "nyse.com", "sgx.com", "jpx.co.jp", "hkexnews.hk", "asx.com.au", "tsx.com",
}
OFFICIAL_SUFFIXES = (".gov", ".gov.in", ".gov.uk", ".nic.in", ".gov.sg", ".gov.au", ".gc.ca", ".europa.eu")
REPUTABLE_DOMAINS = {
    "reuters.com", "bloomberg.com", "ft.com", "wsj.com", "economist.com", "apnews.com", "bbc.com", "cnbc.com",
    "economictimes.indiatimes.com", "livemint.com", "business-standard.com", "thehindubusinessline.com",
    "moneycontrol.com", "nikkei.com", "forbes.com", "fortune.com", "hbr.org", "mckinsey.com",
}
REFERENCE_DOMAINS = {"wikipedia.org", "britannica.com"}      # background only, never for figures
_MULTI_SUFFIX = {"co.in", "co.uk", "com.au", "com.sg", "co.jp", "com.hk", "org.in", "net.in", "ac.in", "gov.in", "gov.uk"}
_CORP = {"inc", "incorporated", "corp", "corporation", "ltd", "limited", "plc", "llc", "llp", "pvt", "private",
         "co", "company", "holdings", "holding", "group", "the", "and", "of"}
TIER_LABELS = {1: "Regulator / exchange / government", 2: "Company-owned or user-provided (self-reported)",
               3: "Reputable press or reference", 4: "Unverified"}
FRESH_RANK = {"current": 0, "later_period": 1, "undated": 2, "prior_year": 3, "stale": 4}


def _host(url: str) -> str:
    h = (urlparse(url).netloc or "").lower().split(":")[0]
    return h[4:] if h.startswith("www.") else h


def _registrable(host: str) -> str:
    parts = host.split(".")
    if len(parts) >= 3 and ".".join(parts[-2:]) in _MULTI_SUFFIX:
        return parts[-3]
    return parts[-2] if len(parts) >= 2 else host


def _extra_trusted() -> set:
    """Extra company-owned domains from .env (TRUSTED_DOMAINS=tcs.com,tata.com) when the name heuristic misses one."""
    return {d.strip().lower().lstrip(".") for d in os.getenv("TRUSTED_DOMAINS", "").split(",") if d.strip()}


def _matches(host: str, domains) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def name_variants(names: Sequence[str]) -> set:
    """Brand tokens and acronyms of the company: 'Tata Consultancy Services Limited' -> tcs, tcsl, tata, ..."""
    out = set()
    for n in names or []:
        words = re.findall(r"[a-z0-9]+", (n or "").lower())
        core = [w for w in words if w not in _CORP]
        for w in core:
            if len(w) >= 3:
                out.add(w)
        if len(core) >= 2:
            out.add("".join(core))
            out.add("".join(w[0] for w in core))
        if len(words) >= 2:
            out.add("".join(w[0] for w in words))
    return {v for v in out if len(v) >= 2}


def freshness(text: str, target_fy: str) -> str:
    years = [int(y) for y in re.findall(r"(?<!\d)(20\d{2})(?!\d)", text or "")]
    for a, b in re.findall(r"(?<!\d)(20\d{2})\s*[-\u2013/]\s*(\d{4}|\d{2})(?!\d)", text or ""):   # 2024-25, 2024/2025
        years.append(int(b) if len(b) == 4 else int(a[:2] + b))
    ty = re.findall(r"(?<!\d)(20\d{2})(?!\d)", target_fy or "")
    if not years or not ty:
        return "undated"
    t, latest = int(ty[-1]), max(years)
    if t in years or (t + 1) in years:
        return "current"
    if latest > t + 1:
        return "later_period"
    if latest == t - 1:
        return "prior_year"
    return "stale"


def assess_source(url: str, title: str = "", snippet: str = "", company_names: Sequence[str] = (),
                  target_fy: str = "") -> Dict[str, Any]:
    """Tier, freshness and permitted use of one source."""
    u = (url or "").strip()
    if not u.lower().startswith(("http://", "https://")):
        tier, why = 2, "Local or user-provided file"
    else:
        host = _host(u)
        if _matches(host, OFFICIAL_DOMAINS) or host.endswith(OFFICIAL_SUFFIXES):
            tier, why = 1, "Official regulator, exchange or government domain"
        elif _matches(host, _extra_trusted()) or _registrable(host) in name_variants(company_names):
            tier, why = 2, "Domain looks company-owned (confirm with an official filing)"
        elif _matches(host, REPUTABLE_DOMAINS) or _matches(host, REFERENCE_DOMAINS):
            tier, why = 3, "Reputable press or reference"
        else:
            tier, why = 4, "Not an official, company-owned or reputable domain"
    fresh = freshness(f"{u} {title} {snippet}", target_fy)
    background_only = tier == 3 and _matches(_host(u), REFERENCE_DOMAINS)
    if tier <= 2:
        use = "facts"
    elif tier == 3:
        use = "background only (no figures)" if background_only else "context; figures only if a tier 1-2 source agrees"
    else:
        use = "lead only: never evidence"
    return {"tier": tier, "tier_label": TIER_LABELS[tier], "reason": why, "freshness": fresh,
            "usable_for": use, "recommended": tier <= 2 and fresh in ("current", "later_period", "undated")}


def rank_key(a: Dict[str, Any]):
    return (a["tier"], FRESH_RANK.get(a["freshness"], 5))


# ---- per-run source register ------------------------------------------------------------------------------
def _reg_path(run_dir: str) -> str:
    return os.path.join(run_dir, "source_register.json")


def load_register(run_dir: str) -> Dict[str, Any]:
    try:
        with open(_reg_path(run_dir), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def register_source(run_dir: str, doc_id: str, url: str, assessment: Dict[str, Any]) -> None:
    reg = load_register(run_dir)
    reg[doc_id] = {"url": url, "tier": assessment["tier"], "tier_label": assessment["tier_label"],
                   "freshness": assessment["freshness"], "usable_for": assessment["usable_for"],
                   "ingested_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        with open(_reg_path(run_dir), "w", encoding="utf-8") as f:
            json.dump(reg, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


def image_policy(url: str, company_names: Sequence[str] = ()):
    """(allowed, credit_text_or_reason) for using a picture from `url` in a report."""
    host, path = _host(url), (urlparse(url).path or "").lower()
    if host == "upload.wikimedia.org":
        if "/wikipedia/commons/" in path:
            return True, "Source: Wikimedia Commons (free licence, attribution required)"
        return False, "Wikipedia-hosted non-free images are not allowed; use a Wikimedia Commons image."
    a = assess_source(url, "", "", company_names, "")
    if a["tier"] <= 2:
        return True, f"Image courtesy of the company or an official source ({host})"
    return False, "Image host is not the company's own site, an official source or Wikimedia Commons."