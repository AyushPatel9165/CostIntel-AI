"""Policy-checked LLM API pricing collector (official pages only; CSV template fallback)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import httpx

from app.collectors.http import CollectorPolicyError, OfficialSourceClient, RobotsDeniedError

LLM_OFFICIAL_SOURCES = {
    "google": "https://ai.google.dev/gemini-api/docs/pricing",
    "openai": "https://openai.com/api/pricing/",
    "anthropic": "https://www.anthropic.com/pricing",
}
TEMPLATE_CSV_PATH = (
    Path(__file__).resolve().parent.parent.parent / "data" / "templates" / "llm_api_pricing.csv"
)


@dataclass(frozen=True)
class LlmPricingCollectorResult:
    status: str
    skipped_sources: list[str]
    template_path: Path
    raw_files: list[Path]
    retrieved_at: datetime


def collect_llm_official_pages(
    *,
    raw_directory: Path,
    transport: httpx.BaseTransport | None = None,
) -> LlmPricingCollectorResult:
    """Check robots.txt and fetch official LLM pricing HTML if permitted; never bypass blocks."""
    retrieved_at = datetime.now(timezone.utc)
    raw_files: list[Path] = []
    skipped: list[str] = []

    with OfficialSourceClient(
        allowed_hosts={"ai.google.dev", "openai.com", "anthropic.com"},
        raw_directory=raw_directory,
        transport=transport,
    ) as client:
        for provider, url in LLM_OFFICIAL_SOURCES.items():
            try:
                _payload, raw_path = client.get_bytes(url, raw_name=f"llm_{provider}.html")
                raw_files.append(raw_path)
            except (RobotsDeniedError, CollectorPolicyError, httpx.HTTPError) as exc:
                skipped.append(f"{provider}: {exc}")

    status = "fetched" if raw_files and not skipped else ("partial" if raw_files else "skipped_use_csv_template")
    return LlmPricingCollectorResult(
        status=status,
        skipped_sources=skipped,
        template_path=TEMPLATE_CSV_PATH,
        raw_files=raw_files,
        retrieved_at=retrieved_at,
    )
