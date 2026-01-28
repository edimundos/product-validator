"""Tests for the sanitizer service."""

import pytest
from app.services.sanitizer import (
    sanitize_text_forbidden_terms,
    detect_subjective_adjectives,
    validate_pain_observable,
    sanitize_inputs,
)


def test_sanitize_text_forbidden_terms():
    """Test that forbidden terms are replaced."""
    text = "Our startup needs to validate product-market fit with this MVP."
    result = sanitize_text_forbidden_terms(text)
    
    assert "startup" not in result.lower()
    assert "validate" not in result.lower() or "evaluation" in result.lower()
    assert "product-market fit" not in result.lower()
    assert "MVP" not in result


def test_detect_subjective_adjectives():
    """Test detection of subjective adjectives."""
    text = "This is a huge opportunity with significant market potential."
    adjectives = detect_subjective_adjectives(text)
    
    assert "huge" in adjectives
    assert "significant" in adjectives


def test_detect_subjective_adjectives_empty():
    """Test that clean text returns no adjectives."""
    text = "The market has 250,000 potential users based on Meta targeting data."
    adjectives = detect_subjective_adjectives(text)
    
    assert len(adjectives) == 0


def test_validate_pain_observable_with_intent():
    """Test that intent claims are flagged."""
    text = "Users would love to have a simpler way to track expenses."
    warnings = validate_pain_observable(text)
    
    assert len(warnings) > 0
    assert any("intent" in w.lower() for w in warnings)


def test_validate_pain_observable_clean():
    """Test that observable behavior passes validation."""
    text = "Users currently spend 2 hours per week manually reconciling their accounts."
    warnings = validate_pain_observable(text)
    
    # Should have no warnings about intent
    assert not any("intent" in w.lower() for w in warnings)


def test_sanitize_inputs_nested():
    """Test that nested inputs are sanitized."""
    inputs = {
        "description": "Our startup's MVP for validation",
        "features": ["Feature for startup growth", "Normal feature"],
        "nested": {
            "value": "Competitor analysis tool"
        }
    }
    
    result = sanitize_inputs(inputs)
    
    assert "startup" not in result["description"].lower()
    assert "startup" not in result["features"][0].lower()
    assert "competitor analysis" not in result["nested"]["value"].lower()
