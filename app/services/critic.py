"""Critic service for QA flag generation."""

import json
import re
from typing import Any

from app.config import FlagSeverity
from app.services.sanitizer import detect_subjective_adjectives


class CriticResult:
    """Result from a critic check."""

    def __init__(
        self,
        severity: str,
        category: str,
        message: str,
        field_path: str | None = None,
    ):
        self.severity = severity
        self.category = category
        self.message = message
        self.field_path = field_path

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "category": self.category,
            "message": self.message,
            "field_path": self.field_path,
        }


def check_subjective_language(content: dict[str, Any], path: str = "") -> list[CriticResult]:
    """
    Detect subjective language that should be replaced with measured claims.

    Args:
        content: Content to analyze
        path: JSON path prefix for field references

    Returns:
        List of critic results
    """
    results = []

    for key, value in content.items():
        current_path = f"{path}.{key}" if path else key

        if isinstance(value, str):
            adjectives = detect_subjective_adjectives(value)
            if adjectives:
                results.append(
                    CriticResult(
                        severity=FlagSeverity.MEDIUM,
                        category="SUBJECTIVE_LANGUAGE",
                        message=f"Contains subjective adjectives without measurement: {', '.join(adjectives)}. Replace with quantified claims.",
                        field_path=current_path,
                    )
                )
        elif isinstance(value, dict):
            results.extend(check_subjective_language(value, current_path))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, dict):
                    results.extend(check_subjective_language(item, f"{current_path}[{i}]"))
                elif isinstance(item, str):
                    adjectives = detect_subjective_adjectives(item)
                    if adjectives:
                        results.append(
                            CriticResult(
                                severity=FlagSeverity.MEDIUM,
                                category="SUBJECTIVE_LANGUAGE",
                                message=f"Contains subjective adjectives: {', '.join(adjectives)}",
                                field_path=f"{current_path}[{i}]",
                            )
                        )

    return results


def check_unfalsifiable_claims(content: dict[str, Any], path: str = "") -> list[CriticResult]:
    """
    Detect claims that cannot be tested or falsified.

    Args:
        content: Content to analyze
        path: JSON path prefix

    Returns:
        List of critic results
    """
    results = []

    # Patterns indicating unfalsifiable claims
    unfalsifiable_patterns = [
        (r"\b(everyone|nobody|always|never)\b", "Universal quantifier used without evidence"),
        (r"\b(obviously|clearly|definitely)\b", "Certainty claim without supporting data"),
        (r"\b(the best|the worst|the only)\b", "Superlative claim requires comparative evidence"),
        (r"\b(will succeed|guaranteed|certain to)\b", "Future certainty claim is unfalsifiable"),
    ]

    def check_text(text: str, field_path: str) -> None:
        for pattern, message in unfalsifiable_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                results.append(
                    CriticResult(
                        severity=FlagSeverity.HIGH,
                        category="UNFALSIFIABLE_CLAIM",
                        message=message,
                        field_path=field_path,
                    )
                )

    for key, value in content.items():
        current_path = f"{path}.{key}" if path else key

        if isinstance(value, str):
            check_text(value, current_path)
        elif isinstance(value, dict):
            results.extend(check_unfalsifiable_claims(value, current_path))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, str):
                    check_text(item, f"{current_path}[{i}]")
                elif isinstance(item, dict):
                    results.extend(check_unfalsifiable_claims(item, f"{current_path}[{i}]"))

    return results


def check_missing_quantification(content: dict[str, Any], path: str = "") -> list[CriticResult]:
    """
    Detect comparative or magnitude claims without numbers.

    Args:
        content: Content to analyze
        path: JSON path prefix

    Returns:
        List of critic results
    """
    results = []

    # Patterns needing quantification
    needs_quantification = [
        (r"\b(many|few|most|some|several)\b", "Vague quantifier - specify a number or percentage"),
        (r"\b(faster|slower|better|worse|cheaper|more expensive)\b", "Comparative without measurement"),
        (r"\b(large|small|big|tiny|huge)\b", "Size claim without measurement"),
        (r"\b(often|rarely|sometimes|frequently)\b", "Frequency claim without measurement"),
        (r"\b(significant|substantial|considerable)\b", "Magnitude claim without measurement"),
    ]

    def check_text(text: str, field_path: str) -> None:
        for pattern, message in needs_quantification:
            if re.search(pattern, text, re.IGNORECASE):
                # Check if there's a number nearby
                if not re.search(r"\d+", text):
                    results.append(
                        CriticResult(
                            severity=FlagSeverity.MEDIUM,
                            category="MISSING_QUANTIFICATION",
                            message=message,
                            field_path=field_path,
                        )
                    )
                    break  # One flag per field is enough

    for key, value in content.items():
        current_path = f"{path}.{key}" if path else key

        if isinstance(value, str):
            check_text(value, current_path)
        elif isinstance(value, dict):
            results.extend(check_missing_quantification(value, current_path))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, str):
                    check_text(item, f"{current_path}[{i}]")
                elif isinstance(item, dict):
                    results.extend(check_missing_quantification(item, f"{current_path}[{i}]"))

    return results


def check_inference_without_falsifier(
    content: dict[str, Any], path: str = ""
) -> list[CriticResult]:
    """
    Detect inferences that lack a falsification test.

    Args:
        content: Content to analyze
        path: JSON path prefix

    Returns:
        List of critic results
    """
    results = []

    # Patterns indicating inference
    inference_patterns = [
        r"\b(therefore|thus|hence|consequently)\b",
        r"\b(implies|suggests|indicates)\b",
        r"\b(we can conclude|it follows that)\b",
        r"\b(based on this|from this)\b",
    ]

    def check_text(text: str, field_path: str) -> None:
        for pattern in inference_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                # Check if there's a falsification condition
                falsifier_patterns = [
                    r"\b(unless|except if|would be falsified by)\b",
                    r"\b(test this by|verify by|check by)\b",
                    r"\b(if we observe|if we see)\b",
                ]
                has_falsifier = any(
                    re.search(fp, text, re.IGNORECASE) for fp in falsifier_patterns
                )
                if not has_falsifier:
                    results.append(
                        CriticResult(
                            severity=FlagSeverity.HIGH,
                            category="INFERENCE_WITHOUT_FALSIFIER",
                            message="Inference made without specifying how to test or falsify it",
                            field_path=field_path,
                        )
                    )
                break

    for key, value in content.items():
        current_path = f"{path}.{key}" if path else key

        if isinstance(value, str):
            check_text(value, current_path)
        elif isinstance(value, dict):
            results.extend(check_inference_without_falsifier(value, current_path))
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, str):
                    check_text(item, f"{current_path}[{i}]")
                elif isinstance(item, dict):
                    results.extend(check_inference_without_falsifier(item, f"{current_path}[{i}]"))

    return results


def check_synthetic_evidence_limits(step_code: str) -> list[CriticResult]:
    """
    Generate mandatory warnings for steps using synthetic evidence.

    Args:
        step_code: The step code

    Returns:
        List of critic results with synthetic evidence warnings
    """
    results = []

    # Steps E and G use synthetic evidence
    if step_code == "E":
        results.append(
            CriticResult(
                severity=FlagSeverity.HIGH,
                category="SYNTHETIC_EVIDENCE_LIMIT",
                message="All interviews are synthetic (AI-generated personas). Findings CANNOT validate: (1) real demand, (2) market size, (3) willingness-to-pay, (4) actual user behavior. Label all conclusions as LOW CONFIDENCE.",
                field_path=None,
            )
        )
    elif step_code == "G":
        results.append(
            CriticResult(
                severity=FlagSeverity.HIGH,
                category="SYNTHETIC_EVIDENCE_LIMIT",
                message="WTP estimates are derived from synthetic evidence only. These are hypothetical bounds, not validated prices. Real WTP requires actual purchase behavior or payment experiments.",
                field_path=None,
            )
        )

    return results


def run_all_critics(content: dict[str, Any], step_code: str) -> list[CriticResult]:
    """
    Run all critic checks on content.

    Args:
        content: Content to analyze
        step_code: The step code

    Returns:
        Combined list of all critic results
    """
    results = []

    # Run each check
    results.extend(check_subjective_language(content))
    results.extend(check_unfalsifiable_claims(content))
    results.extend(check_missing_quantification(content))
    results.extend(check_inference_without_falsifier(content))
    results.extend(check_synthetic_evidence_limits(step_code))

    return results


def check_cross_step_contradictions(
    current_content: dict[str, Any],
    previous_outputs: dict[str, dict[str, Any]],
) -> list[CriticResult]:
    """
    Detect contradictions between current step and previous canonical outputs.

    Args:
        current_content: Current step's content
        previous_outputs: Dict of previous step outputs keyed by step code

    Returns:
        List of contradiction flags
    """
    results = []

    # Example: Check if geography changed
    current_geo = None
    if "geography" in current_content:
        current_geo = current_content["geography"]

    for step_code, output in previous_outputs.items():
        if "geography" in output:
            prev_geo = output["geography"]
            if current_geo and prev_geo and current_geo.lower() != prev_geo.lower():
                results.append(
                    CriticResult(
                        severity=FlagSeverity.MEDIUM,
                        category="CROSS_STEP_CONTRADICTION",
                        message=f"Geography changed from '{prev_geo}' (Step {step_code}) to '{current_geo}'. Ensure consistency.",
                        field_path="geography",
                    )
                )

    return results
