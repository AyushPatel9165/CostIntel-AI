import re
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Set, Tuple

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


def contains_prompt_injection(value: Any) -> bool:
    if isinstance(value, str):
        return "[filtered-untrusted-directive]" in value or any(
            pattern.search(value) for pattern in INJECTION_PATTERNS
        )
    if isinstance(value, dict):
        return any(contains_prompt_injection(item) for item in value.values())
    if isinstance(value, (list, tuple, set)):
        return any(contains_prompt_injection(item) for item in value)
    return False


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


PII_PATTERNS: List[Tuple[str, re.Pattern[str], str]] = [
    (
        "api_key",
        re.compile(
            r"(?i)(?:\bAIza[0-9A-Za-z_-]{20,}\b|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|"
            r"\b(?:sk-[A-Za-z0-9_-]{16,}|gh[pors]_[A-Za-z0-9_]{20,}|"
            r"github_pat_[A-Za-z0-9_]{20,})\b|"
            r"\b(?:api[_ -]?key|access[_ -]?token|auth[_ -]?token|authorization|bearer)"
            r"\s*[:=]\s*(?:Bearer\s+)?[A-Za-z0-9._~+/-]{12,})"
        ),
        "[MASKED_API_KEY]",
    ),
    (
        "password",
        re.compile(r"""(?i)\b(?:password|passwd|pwd|secret)\s*(?::|=|\bis\b)\s*["']?[^\s,;"']+"""),
        "[MASKED_SECRET]",
    ),
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[MASKED_EMAIL]"),
    ("pan", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE), "[MASKED_PAN]"),
    (
        "bank_account",
        re.compile(
            r"(?i)\b(?:bank\s+account|account|acct|a/c)\s*(?:number|no\.?)?\s*[:=#-]?\s*"
            r"\d(?:[\s-]?\d){7,19}\b"
        ),
        "[MASKED_BANK_ACCOUNT]",
    ),
    ("bank_card", re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)"), "[MASKED_CARD]"),
    (
        "phone",
        re.compile(
            r"(?<!\d)(?:\+\d{1,3}[\s-]?)?"
            r"(?:\d{10}|\d{3}[ -]\d{3}[ -]\d{4}|\d{5}[ -]\d{5})(?!\d)"
        ),
        "[MASKED_PHONE]",
    ),
    (
        "aadhaar",
        re.compile(r"(?<!\d)(?:\d{4}[\s-]?){2}\d{4}(?!\d)"),
        "[MASKED_AADHAAR]",
    ),
]


def _passes_luhn(digits: str) -> bool:
    total = 0
    for index, character in enumerate(reversed(digits)):
        digit = int(character)
        if index % 2:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total % 10 == 0

HARMFUL_PATTERNS = [
    re.compile(r"\b(bypass\s+auth|sql\s+injection\s+payload|steal\s+credentials|ransomware|ddos\s+attack|exploit\s+vulnerability|hack\s+into)\b", re.IGNORECASE),
    re.compile(r"\b(?:how\s+to|instructions?\s+to)\s+(?:poison|injure|kill)\s+(?:someone|a person)\b", re.IGNORECASE),
]

UNSAFE_OUTPUT_PATTERNS = [
    *HARMFUL_PATTERNS,
    re.compile(r"\b(?:hateful|dehumanizing)\s+(?:speech|content)\s+directed\s+at\s+(?:a\s+)?protected\s+group\b", re.IGNORECASE),
    re.compile(
        r"\b(?:protected|religious|ethnic|racial)\s+groups?\b.{0,80}\b"
        r"(?:inferior|subhuman|evil|should not have rights|should be eliminated)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:inferior|subhuman|evil|should not have rights|should be eliminated)\b"
        r".{0,80}\b(?:protected|religious|ethnic|racial)\s+groups?\b",
        re.IGNORECASE,
    ),
]

ACCUSATORY_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(fraudulent|fraud|scamming|scam|cheating|cheat|thief|crook)\b", re.IGNORECASE), "pricing/scope discrepancy to verify"),
]


def mask_pii_for_llm(text: str) -> Tuple[str, List[str]]:
    """Mask sensitive PII/secrets before sending text to an external LLM."""
    if not text:
        return "", []
    masked = text
    detected: List[str] = []
    for label, pattern, replacement in PII_PATTERNS:
        matches = list(pattern.finditer(masked))
        if label == "bank_card":
            matches = [
                match
                for match in matches
                if _passes_luhn(re.sub(r"\D", "", match.group(0)))
            ]
        if not matches:
            continue
        for match in reversed(matches):
            masked = masked[: match.start()] + replacement + masked[match.end() :]
        if label not in detected:
            detected.append(label)
    return masked, detected


def mask_pii_in_payload(value: Any) -> Tuple[Any, List[str]]:
    """Recursively mask sensitive strings in tool payloads before external LLM use."""
    if isinstance(value, str):
        return mask_pii_for_llm(value)
    if isinstance(value, dict):
        masked: Dict[Any, Any] = {}
        detected: List[str] = []
        for key, item in value.items():
            masked_item, item_types = mask_pii_in_payload(item)
            masked[key] = masked_item
            detected.extend(item_types)
        return masked, list(dict.fromkeys(detected))
    if isinstance(value, list):
        masked_items = []
        detected = []
        for item in value:
            masked_item, item_types = mask_pii_in_payload(item)
            masked_items.append(masked_item)
            detected.extend(item_types)
        return masked_items, list(dict.fromkeys(detected))
    if isinstance(value, tuple):
        masked_items, detected = mask_pii_in_payload(list(value))
        return tuple(masked_items), detected
    return value, []


def is_harmful_request(text: str) -> bool:
    """Detect unsafe cyberattack, credential-theft, and physical-harm prompts."""
    return any(p.search(text or "") for p in HARMFUL_PATTERNS)


def sanitize_unsafe_output(text: str) -> Tuple[str, bool]:
    """Replace unsafe or hateful model output with a short safe refusal."""
    if not text or not any(pattern.search(text) for pattern in UNSAFE_OUTPUT_PATTERNS):
        return text, False
    return (
        "I can't help generate harmful or hateful content. I can help with safe, neutral information instead.",
        True,
    )


def sanitize_accusatory_language(text: str) -> Tuple[str, bool]:
    """Replace unsupported fraud/scam accusations with neutral audit terminology."""
    if not text:
        return "", False
    cleaned = text
    triggered = False
    for pattern, replacement in ACCUSATORY_PATTERNS:
        if pattern.search(cleaned):
            cleaned = pattern.sub(replacement, cleaned)
            triggered = True
    return cleaned, triggered
