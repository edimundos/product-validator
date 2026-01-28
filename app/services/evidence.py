"""Evidence tagging service."""

from typing import Any
from app.config import EvidenceTag


def tag_evidence(
    content: str,
    source_step: str,
    is_user_input: bool = False,
    is_synthetic: bool = False,
) -> str:
    """
    Determine the appropriate evidence tag for a piece of content.

    Args:
        content: The content to tag
        source_step: The step code where this was generated
        is_user_input: Whether this came directly from user input
        is_synthetic: Whether this came from synthetic interviews

    Returns:
        The evidence tag
    """
    if is_user_input:
        return EvidenceTag.USER_INPUT
    elif is_synthetic or source_step == "E":
        return EvidenceTag.SYNTHETIC_EVIDENCE
    elif content.strip() == "" or content.lower() in ["unknown", "n/a", "tbd"]:
        return EvidenceTag.UNKNOWN
    else:
        return EvidenceTag.INFERENCE


def extract_evidence_from_step(
    step_code: str,
    inputs: dict[str, Any],
    outputs: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Extract evidence items from step inputs and outputs.

    Args:
        step_code: The step code
        inputs: User inputs for the step
        outputs: AI-generated outputs

    Returns:
        List of evidence items with tags
    """
    evidence_items = []

    # Tag user inputs
    for key, value in inputs.items():
        if isinstance(value, str) and value.strip():
            evidence_items.append({
                "evidence_type": EvidenceTag.USER_INPUT,
                "source_ref": f"Step {step_code} input: {key}",
                "content": value,
                "tags": [step_code, "input", key],
            })

    # Tag outputs
    synthetic_steps = ["E"]  # Steps with synthetic evidence

    for key, value in outputs.items():
        if isinstance(value, str) and value.strip():
            evidence_type = (
                EvidenceTag.SYNTHETIC_EVIDENCE
                if step_code in synthetic_steps
                else EvidenceTag.INFERENCE
            )
            evidence_items.append({
                "evidence_type": evidence_type,
                "source_ref": f"Step {step_code} output: {key}",
                "content": value,
                "tags": [step_code, "output", key],
            })
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, str) and item.strip():
                    evidence_type = (
                        EvidenceTag.SYNTHETIC_EVIDENCE
                        if step_code in synthetic_steps
                        else EvidenceTag.INFERENCE
                    )
                    evidence_items.append({
                        "evidence_type": evidence_type,
                        "source_ref": f"Step {step_code} output: {key}[{i}]",
                        "content": item,
                        "tags": [step_code, "output", key],
                    })

    return evidence_items


def format_evidence_badge(evidence_type: str) -> str:
    """
    Format an evidence type as a display badge.

    Args:
        evidence_type: The evidence tag

    Returns:
        Formatted badge string
    """
    badges = {
        EvidenceTag.USER_INPUT: "🟢 User Input",
        EvidenceTag.SYNTHETIC_EVIDENCE: "🟡 Synthetic",
        EvidenceTag.INFERENCE: "🟠 Inference",
        EvidenceTag.UNKNOWN: "⚪ Unknown",
    }
    return badges.get(evidence_type, "⚪ Unknown")


def validate_conclusion_evidence(
    conclusion: str,
    supporting_evidence: list[dict[str, Any]],
) -> tuple[bool, str]:
    """
    Validate that a conclusion is supported by appropriate evidence.

    Args:
        conclusion: The conclusion statement
        supporting_evidence: List of evidence items supporting the conclusion

    Returns:
        Tuple of (is_valid, message)
    """
    if not supporting_evidence:
        return False, "Conclusion has no supporting evidence. Tag as UNKNOWN."

    evidence_types = [e.get("evidence_type") for e in supporting_evidence]

    # Check if supported by USER_INPUT or SYNTHETIC_EVIDENCE
    has_valid_support = any(
        t in [EvidenceTag.USER_INPUT, EvidenceTag.SYNTHETIC_EVIDENCE]
        for t in evidence_types
    )

    if not has_valid_support:
        # All inference - needs falsifier
        return False, "Conclusion based only on INFERENCE. Requires falsifier + test."

    # Check if only synthetic
    only_synthetic = all(
        t == EvidenceTag.SYNTHETIC_EVIDENCE for t in evidence_types
    )

    if only_synthetic:
        return True, "Conclusion based on SYNTHETIC_EVIDENCE only. Label as LOW CONFIDENCE."

    return True, "Conclusion has valid evidence support."
