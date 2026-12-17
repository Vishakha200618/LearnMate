"""
LearnMate Input/Output Guardrails
Validates and sanitises all inputs before sending to IBM Granite,
and validates all outputs before displaying to users.
"""

import re
import logging
from typing import Tuple, List

from config import MAX_INPUT_LENGTH

logger = logging.getLogger(__name__)

# ─── Prompt Injection Patterns ────────────────────────────────────────────────
_INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions",
    r"disregard\s+(all\s+)?instructions",
    r"you\s+are\s+now\s+(a\s+)?(?!learnmate)",
    r"act\s+as\s+(?!a?\s*(student|teacher|learner|coach))",
    r"forget\s+(everything|all|your\s+instructions)",
    r"jailbreak",
    r"dan\s+mode",
    r"evil\s+mode",
    r"bypass\s+(all\s+)?restriction",
    r"<\s*script",
    r"system\s+prompt\s*:",
    r"new\s+instructions\s*:",
]

# ─── Inappropriate Content Patterns ───────────────────────────────────────────
_INAPPROPRIATE_PATTERNS = [
    r"\b(hack|exploit|crack|phish|malware|ransomware|ddos)\b",
    r"how\s+to\s+(steal|cheat|plagiarise|plagiarize)",
    r"generate\s+(hate|racist|sexist|violent)\s+content",
]

# ─── Sensitive Data Patterns ──────────────────────────────────────────────────
_SENSITIVE_PATTERNS = [
    r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{4}\b",   # credit card
    r"\b\d{3}-\d{2}-\d{4}\b",                        # SSN
    r"password\s*[:=]\s*\S+",                         # passwords
    r"api[_\s]?key\s*[:=]\s*\S+",                    # API keys
]


def validate_input(text: str) -> Tuple[bool, str]:
    """
    Validate user input against guardrails.
    Returns (is_valid, reason). is_valid=True means input is safe.
    """
    if not text or not text.strip():
        return False, "Input cannot be empty."

    if len(text) > MAX_INPUT_LENGTH:
        return False, f"Input exceeds maximum length of {MAX_INPUT_LENGTH} characters."

    text_lower = text.lower()

    for pattern in _INJECTION_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.warning("Prompt injection detected: %s", pattern)
            return False, "⚠️ This request appears to contain instructions that could manipulate the AI. Please rephrase your question."

    for pattern in _INAPPROPRIATE_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.warning("Inappropriate content detected: %s", pattern)
            return False, "⚠️ This request is outside the scope of LearnMate's educational focus."

    for pattern in _SENSITIVE_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE):
            logger.warning("Sensitive data detected in input.")
            return False, "⚠️ Please do not include sensitive personal or financial information."

    return True, ""


def sanitise_input(text: str) -> str:
    """Remove potentially harmful characters while preserving educational content."""
    # Remove control characters except newline and tab
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    # Collapse excessive whitespace
    cleaned = re.sub(r"\n{4,}", "\n\n\n", cleaned)
    cleaned = re.sub(r" {5,}", "    ", cleaned)
    return cleaned.strip()


def validate_output(text: str) -> Tuple[bool, str]:
    """
    Validate AI-generated output before displaying to students.
    Returns (is_valid, cleaned_text).
    """
    if not text or len(text.strip()) < 5:
        return False, ""

    # Remove any leaked credential-like patterns
    for pattern in _SENSITIVE_PATTERNS:
        text = re.sub(pattern, "[REDACTED]", text, flags=re.IGNORECASE)

    # Flag if output contains fabricated guarantees
    guarantee_patterns = [
        r"guarantee(s|d)?\s+(you|your|a)\s+(job|salary|employment|income)",
        r"100%\s+(job|placement|success)\s+guarantee",
    ]
    for pattern in guarantee_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            text += "\n\n*Disclaimer: AI-generated content. Career outcomes depend on individual effort and market conditions.*"
            break

    return True, text.strip()


def add_ai_label(text: str) -> str:
    """Prepend a label indicating the content is AI-generated."""
    return f"🤖 *AI-Generated Content (IBM Granite · ibm/granite-4-h-small)*\n\n{text}"


def validate_name(name: str) -> Tuple[bool, str]:
    """Validate student name."""
    if not name or len(name.strip()) < 2:
        return False, "Name must be at least 2 characters."
    if len(name) > 100:
        return False, "Name must be under 100 characters."
    if not re.match(r"^[a-zA-Z\s'\-\.]+$", name.strip()):
        return False, "Name should contain only letters, spaces, apostrophes, or hyphens."
    return True, ""


def validate_email(email: str) -> Tuple[bool, str]:
    """Validate email format."""
    pattern = r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email.strip()):
        return False, "Please enter a valid email address."
    return True, ""


def get_guardrail_summary() -> List[str]:
    """Return human-readable list of active guardrails."""
    return [
        "✅ Input length limit enforced (max 2,000 characters)",
        "✅ Prompt injection detection active",
        "✅ Inappropriate content filter enabled",
        "✅ Sensitive data pattern detection (credit cards, SSNs, passwords)",
        "✅ Output sanitisation and validation",
        "✅ Credential pattern redaction in outputs",
        "✅ Employment guarantee disclaimer injection",
        "✅ AI-generated content labelling",
        "✅ Name and email format validation",
    ]
