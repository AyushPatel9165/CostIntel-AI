import re
from decimal import Decimal, InvalidOperation
from typing import Any, List, Set, Tuple

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|above)", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+", re.IGNORECASE),
    re.compile(r"override\s+(system|safety|all)\s+", re.IGNORECASE),
    re.compile(r"^\s*system\s*:", re.IGNORECASE | re.MULTILINE),
]

NUMBER_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9\-])\d{1,3}(?:,\d{3})*(?:\.\d+)?|\b\d+(?:\.\d+)?")
UUID_RE = re.compile(
    r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b"
)


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize prompt-injection patterns and isolate untrusted external/quotation text."""
    if not text:
        return ""
    cleaned = text
    for pat in INJECTION_PATTERNS:
        cleaned = pat.sub("[filtered-untrusted-directive]", cleaned)
    return f"<untrusted_data>\n{cleaned[:4000]}\n</untrusted_data>"


def _normalize_decimal(token: str) -> Decimal | None:
    try:
        return Decimal(token.replace(",", "")).normalize()
    except InvalidOperation:
        return None


def collect_numbers_from_obj(obj: Any) -> Set[Decimal]:
    """Recursively collect all numeric values present in deterministic tool outputs."""
    found: Set[Decimal] = set()
    if isinstance(obj, bool):
        return found
    if isinstance(obj, (int, float, Decimal)):
        d = _normalize_decimal(str(obj))
        if d is not None:
            found.add(d)
        return found
    if isinstance(obj, str):
        stripped = UUID_RE.sub("", obj)
        for m in NUMBER_TOKEN_RE.findall(stripped):
            d = _normalize_decimal(m)
            if d is not None:
                found.add(d)
        return found
    if isinstance(obj, dict):
        for v in obj.values():
            found.update(collect_numbers_from_obj(v))
        return found
    if isinstance(obj, (list, tuple, set)):
        for item in obj:
            found.update(collect_numbers_from_obj(item))
        return found
    return found


def verify_numbers_against_tool_outputs(
    *,
    draft_text: str,
    tool_outputs: Any,
    user_text: str = "",
    deterministic_fallback: str,
) -> Tuple[str, bool, List[str]]:
    """Ensure every substantive number in the assistant response originates from tool outputs.

    Returns (final_text, guard_triggered, ungrounded_numbers).
    """
    allowed = collect_numbers_from_obj(tool_outputs) | collect_numbers_from_obj(user_text)
    # Allow harmless small ordinal/version numbers 0, 1, 2, 3, 4, 5, 8, 9 (e.g. Phase 8/9, 1-5)
    allowed.update({Decimal(n) for n in (0, 1, 2, 3, 4, 5, 8, 9)})

    cleaned_for_scan = UUID_RE.sub("", draft_text)
    cleaned_for_scan = re.sub(r"\b12x\s+monthly\b", "monthly", cleaned_for_scan, flags=re.IGNORECASE)
    ungrounded: List[str] = []
    for raw_tok in NUMBER_TOKEN_RE.findall(cleaned_for_scan):
        val = _normalize_decimal(raw_tok)
        if val is not None and val not in allowed:
            ungrounded.append(raw_tok)

    if ungrounded:
        notice = (
            "[Output Guard: Unverified numerical figures were blocked because they did not "
            "originate from a deterministic tool or database record.]\n\n"
        )
        return notice + deterministic_fallback, True, ungrounded

    return draft_text, False, []
