"""Sanitizer for out-of-context enforcement and input validation."""

import re
from typing import Any

from app.config import FORBIDDEN_TERMS


# Replacement mappings for forbidden terms
TERM_REPLACEMENTS = {
    "startup": "organization",
    "MVP": "initial version",
    "validation": "evaluation",
    "product-market fit": "target alignment",
    "landing page experiment": "audience test",
    "competitor analysis": "alternative review",
    "go-to-market": "distribution approach",
    "pricing strategy": "value exchange model",
}


def sanitize_text_forbidden_terms(text: str) -> str:
    """
    Replace forbidden business context terms with neutral placeholders.

    Args:
        text: Input text to sanitize

    Returns:
        Sanitized text with forbidden terms replaced
    """
    result = text
    for term in FORBIDDEN_TERMS:
        # Case-insensitive replacement
        pattern = re.compile(re.escape(term), re.IGNORECASE)
        replacement = TERM_REPLACEMENTS.get(term.lower(), "[context-neutral term]")
        result = pattern.sub(replacement, result)
    return result


def strip_business_context_phrases(text: str) -> str:
    """
    Remove common business context phrases that might bias AI responses.

    Args:
        text: Input text to strip

    Returns:
        Text with business phrases removed
    """
    patterns = [
        r"\b(we're building|we are building|building a)\s+",
        r"\b(our startup|my startup|the startup)\s+",
        r"\b(raise funding|seeking investment|investors)\s+",
        r"\b(scale the business|grow the company)\s+",
        r"\b(market opportunity|market potential)\s+",
    ]

    result = text
    for pattern in patterns:
        result = re.sub(pattern, "", result, flags=re.IGNORECASE)

    return result.strip()


def sanitize_inputs(inputs: dict[str, Any]) -> dict[str, Any]:
    """
    Sanitize a dictionary of inputs by applying forbidden term replacement.

    Args:
        inputs: Dictionary of input values

    Returns:
        Sanitized dictionary
    """
    sanitized = {}
    for key, value in inputs.items():
        if isinstance(value, str):
            sanitized[key] = sanitize_text_forbidden_terms(value)
        elif isinstance(value, list):
            sanitized[key] = [
                sanitize_text_forbidden_terms(v) if isinstance(v, str) else v
                for v in value
            ]
        elif isinstance(value, dict):
            sanitized[key] = sanitize_inputs(value)
        else:
            sanitized[key] = value
    return sanitized


def enforce_geography_presence(inputs: dict[str, Any]) -> list[str]:
    """
    Check if geography is specified in inputs.

    Args:
        inputs: Dictionary of input values

    Returns:
        List of warning messages if geography is missing
    """
    warnings = []

    # Check for geography field
    geography = inputs.get("geography")
    if not geography or geography.lower() in ["unknown", "global", "worldwide", ""]:
        warnings.append(
            "Geography not specified. Results may default to US-centric assumptions. "
            "Consider specifying a target geography (e.g., 'EU', 'UK', 'US', 'APAC')."
        )

    return warnings


# Subjective adjective detection
SUBJECTIVE_ADJECTIVES = [
    "huge",
    "significant",
    "amazing",
    "incredible",
    "awesome",
    "fantastic",
    "great",
    "excellent",
    "wonderful",
    "massive",
    "tremendous",
    "revolutionary",
    "game-changing",
    "disruptive",
    "innovative",
    "cutting-edge",
    "state-of-the-art",
    "world-class",
    "best-in-class",
    "leading",
    "premier",
    "top-tier",
]


def detect_subjective_adjectives(text: str) -> list[str]:
    """
    Detect subjective adjectives in text that should be replaced with measured claims.

    Args:
        text: Input text to analyze

    Returns:
        List of found subjective adjectives
    """
    found = []
    text_lower = text.lower()
    for adj in SUBJECTIVE_ADJECTIVES:
        if re.search(rf"\b{re.escape(adj)}\b", text_lower):
            found.append(adj)
    return found


def validate_pain_observable(text: str) -> list[str]:
    """
    Validate that pain description uses observable behavior, not subjective claims.

    Args:
        text: Pain description text

    Returns:
        List of validation warnings
    """
    warnings = []

    # Check for subjective adjectives
    subjective = detect_subjective_adjectives(text)
    if subjective:
        warnings.append(
            f"Pain description contains subjective adjectives without measurement: {', '.join(subjective)}. "
            "Replace with observable behaviors or quantified values."
        )

    # Check for intent claims without past behavior
    intent_patterns = [
        r"\b(would love|would buy|would pay|would use)\b",
        r"\b(wants to|want to|willing to)\b",
        r"\b(interested in|excited about)\b",
    ]
    for pattern in intent_patterns:
        if re.search(pattern, text, re.IGNORECASE):
            warnings.append(
                "Pain description contains intent claims without past behavior evidence. "
                "Replace with observable actions: 'Users currently do X' instead of 'Users would do X'."
            )
            break

    return warnings
