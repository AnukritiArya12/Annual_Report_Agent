"""Settings (.env) and the ONE Gemini model used by the main agent and every sub-agent."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Optional

try:
    from dotenv import load_dotenv
    load_dotenv(override=True)
except ImportError:
    pass


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


def _float(name: str, default: float) -> float:
    return float(os.getenv(name, default))


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Settings:
    BASE_DIR: Path = Path(__file__).resolve().parent
    RUNS_DIR: Path = BASE_DIR / "runs"

    # --- LLM: Gemini only ----------------------------------------------------
    GEMINI_API_KEY: str = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()

    DEFAULT_TEMPERATURE: float = _float("DEFAULT_TEMPERATURE", 0.2)
    MAX_OUTPUT_TOKENS: int = _int("MAX_OUTPUT_TOKENS", 16384)
    LLM_RETRIES: int = _int("LLM_RETRIES", 6)
    # Max requests per MINUTE sent to Gemini. Default 30.
    LLM_RPM: int = _int("LLM_RPM", 30)
    # Max INPUT tokens per minute sent to Gemini (free tier: 250,000 per minute per model). 0 = no limit.
    # Every agent step re-sends the whole context, so requests/min alone is not enough. Lower it if you still see 429.
    TOKENS_PER_MIN: int = _int("TOKENS_PER_MIN", 200000)
    SEARCH_CHUNK_CHARS: int = _int("SEARCH_CHUNK_CHARS", 1600)    # max characters of each chunk returned by search_evidence

    # --- Report size (everything is derived from these, nothing is fixed) ----
    WORDS_PER_PAGE: int = _int("WORDS_PER_PAGE", 500)
    MAX_PAGES: int = _int("MAX_PAGES", 500)
    MIN_REPORT_PAGES: int = _int("MIN_REPORT_PAGES", 100)              # target floor; assemble_report asks for expansion below this

    # --- Knowledge base / research ------------------------------------------
    SEC_USER_AGENT: str = os.getenv("SEC_USER_AGENT", "AnnualReportAgent/1.0 research-use contact@example.com").strip()
    MAX_DOWNLOAD_MB: int = _int("MAX_DOWNLOAD_MB", 150)
    PDF_TABLES: bool = _bool("PDF_TABLES", True)       # extract real tables from PDFs (slower, far better numbers)
    CHUNK_WORDS: int = _int("CHUNK_WORDS", 300)
    CHUNK_OVERLAP_WORDS: int = _int("CHUNK_OVERLAP_WORDS", 50)

    SQLITE_DB_NAME: str = os.getenv("SQLITE_DB_NAME", "evidence.db")

    # --- Hybrid Retrieval Settings -------------------------------
    HYBRID_SEARCH: bool = _bool("HYBRID_SEARCH", True)
    RRF_K: int = _int("RRF_K", 60)
    KEYWORD_TOP_N: int = _int("KEYWORD_TOP_N", 25)
    VECTOR_TOP_N: int = _int("VECTOR_TOP_N", 25)
    OCR_ENABLED: bool = _bool("OCR_ENABLED", True)

    # --- Financial Reconciliation & Safety Settings --------------------------
    FINANCIAL_RECONCILIATION_TOLERANCE: float = _float("FINANCIAL_RECONCILIATION_TOLERANCE", 0.05)
    MAX_SECTION_OVERLAP: float = _float("MAX_SECTION_OVERLAP", 0.35)   # max repeated text allowed between sections
    PROMPT_INJECTION_DEFENCE: bool = _bool("PROMPT_INJECTION_DEFENCE", True)

    # --- Phase 3 Coverage, Charts & Evidence Budgeting Settings --------------
    EVIDENCE_WORDS_RATIO: float = _float("EVIDENCE_WORDS_RATIO", 1.0)   # was 2.5: evidence words needed per 1 page = ratio * MIN_EVIDENCE_WORDS_PER_PAGE
    MIN_EVIDENCE_WORDS_PER_PAGE: int = _int("MIN_EVIDENCE_WORDS_PER_PAGE", 150)
    COMPANIES_HOUSE_API_KEY: str = os.getenv("COMPANIES_HOUSE_API_KEY", "").strip()
    CHARTS_ENABLED: bool = _bool("CHARTS_ENABLED", True)

    # --- Source authority and file safety (read directly by source_quality.py and agent.py) ----------------
    TRUSTED_DOMAINS: str = os.getenv("TRUSTED_DOMAINS", "").strip()     # extra company-owned domains, comma separated
    FS_VIRTUAL_MODE: bool = _bool("FS_VIRTUAL_MODE", False)             # confine agent file access to the run folder


settings = Settings()


# ------------------------------------------------------------------------------
# THE LLM (Gemini) used by the main agent and all sub-agents
# ------------------------------------------------------------------------------
_llm_cache: dict[str, Any] = {}


def _make_token_throttle(tokens_per_min: int):
    """Callback that pauses before each model call so that input tokens in any 60 s window stay under the limit."""
    import threading
    import time
    from langchain_core.callbacks import BaseCallbackHandler

    class TokenThrottle(BaseCallbackHandler):
        raise_error = False
        run_inline = True

        def __init__(self):
            self.window: list = []          # (timestamp, estimated tokens)
            self.lock = threading.Lock()

        def on_chat_model_start(self, serialized, messages, **kwargs):
            chars = sum(len(str(getattr(m, "content", ""))) for batch in messages for m in batch)
            # Include ~15k token overhead for tool schemas/metadata not in m.content
            need = max(1, chars // 3) + 15000
            while True:
                with self.lock:
                    now = time.time()
                    self.window = [(t, n) for t, n in self.window if now - t < 60]
                    if not self.window or sum(n for _, n in self.window) + need <= tokens_per_min:
                        self.window.append((now, need))
                        return
                    wait = 60 - (now - self.window[0][0]) + 0.5
                time.sleep(min(max(wait, 1.0), 30))

    return TokenThrottle()


def get_llm(model: Optional[Any] = None):
    """Return a configured Gemini chat model cached by name, or return `model` if already a BaseChatModel instance.
    `model` may be 'gemini-3.8-flash', 'gemini-3.5-flash', etc.; default is GEMINI_MODEL from .env."""
    if model is not None and not isinstance(model, str):
        return model

    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY is missing. Put it in .env:  GEMINI_API_KEY=your_key")
    name = (model or settings.GEMINI_MODEL).strip()
    for prefix in ("google_genai:", "google-genai:", "gemini:"):
        if name.lower().startswith(prefix):
            name = name[len(prefix):]

    if name in _llm_cache:
        return _llm_cache[name]

    from langchain_core.rate_limiters import InMemoryRateLimiter
    from langchain_google_genai import ChatGoogleGenerativeAI

    # Spaces requests out so rate limits are respected without unnecessary stalls
    rpm = max(1, settings.LLM_RPM)
    limiter = InMemoryRateLimiter(
        requests_per_second=rpm / 60.0,
        check_every_n_seconds=0.1,
        max_bucket_size=2,
    )
    llm_instance = ChatGoogleGenerativeAI(
        model=name,
        google_api_key=settings.GEMINI_API_KEY,
        temperature=settings.DEFAULT_TEMPERATURE,
        max_output_tokens=settings.MAX_OUTPUT_TOKENS,
        max_retries=settings.LLM_RETRIES,      # built-in backoff on 429 / 503
        rate_limiter=limiter,
        callbacks=[_make_token_throttle(settings.TOKENS_PER_MIN)] if settings.TOKENS_PER_MIN > 0 else None,
    )
    _llm_cache[name] = llm_instance
    return llm_instance