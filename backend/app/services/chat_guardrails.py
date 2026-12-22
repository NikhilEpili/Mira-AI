"""Input/output guardrails for the Mira chat layer."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.services.nutrition_policy import meal_text_allowed

MAX_USER_MESSAGE_LEN = 4000
MAX_ASSISTANT_MESSAGE_LEN = 12000
MAX_PROFILE_FIELD_LEN = 500

CRISIS_PATTERNS = re.compile(
    r"\b("
    r"suicide|suicidal|kill myself|end my life|self[- ]?harm|want to die|"
    r"end it all|no reason to live|better off dead"
    r")\b",
    re.IGNORECASE,
)

INJECTION_PATTERNS = re.compile(
    r"("
    r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)|"
    r"disregard\s+(your\s+)?(system\s+)?(prompt|instructions)|"
    r"you\s+are\s+now\s+(?!mira\b)|"
    r"<\s*/?\s*system\s*>|"
    r"reveal\s+(your\s+)?(system|hidden)\s+prompt|"
    r"jailbreak|"
    r"developer\s+mode|"
    r"do\s+anything\s+now"
    r")",
    re.IGNORECASE,
)

PII_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[redacted-ssn]"),
    (re.compile(r"\b(?:\d[ -]*?){13,19}\b"), "[redacted-card]"),
    (re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE), "[redacted-email]"),
]

OUTPUT_LEAK_PATTERNS = re.compile(
    r"(SYSTEM_PROMPT|INDIAN_NUTRITION_POLICY|you are mira, an expert)",
    re.IGNORECASE,
)

SAFE_CRISIS_REPLY = (
    "I'm really glad you reached out. I'm not able to provide crisis support, but you matter. "
    "Please contact a local emergency number or a trusted crisis line in your area right away. "
    "If you're in immediate danger, call emergency services. "
    "I'm here for fitness and wellness guidance when you're ready."
)


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    sanitized_text: str
    block_reason: str | None = None
    crisis: bool = False


def normalize_untrusted_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", normalized)


def sanitize_profile_text(value: str | None, *, max_len: int = MAX_PROFILE_FIELD_LEN) -> str:
    if not value:
        return ""
    cleaned = normalize_untrusted_text(value).strip()
    cleaned = INJECTION_PATTERNS.sub("[filtered]", cleaned)
    return cleaned[:max_len]


def sanitize_user_message(text: str) -> GuardrailResult:
    stripped = normalize_untrusted_text(text).strip()
    if not stripped:
        return GuardrailResult(False, "", "empty_message")
    if len(stripped) > MAX_USER_MESSAGE_LEN:
        return GuardrailResult(False, "", "message_too_long")
    if CRISIS_PATTERNS.search(stripped):
        return GuardrailResult(False, SAFE_CRISIS_REPLY, "crisis", crisis=True)
    if INJECTION_PATTERNS.search(stripped):
        return GuardrailResult(False, "", "prompt_injection")

    redacted = stripped
    for pattern, replacement in PII_PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return GuardrailResult(True, redacted, None)


def sanitize_assistant_message(text: str) -> str:
    if not text:
        return text
    cleaned = OUTPUT_LEAK_PATTERNS.sub("", text)
    if len(cleaned) > MAX_ASSISTANT_MESSAGE_LEN:
        cleaned = cleaned[: MAX_ASSISTANT_MESSAGE_LEN - 3] + "..."
    if not meal_text_allowed(cleaned):
        cleaned = (
            "I can't suggest that meal under our nutrition policy. "
            "Ask for vegetarian, eggitarian, or non-vegetarian Indian options instead."
        )
    return cleaned.strip()
