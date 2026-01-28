"""Tests for the critic service."""

import pytest
from app.services.critic import (
    check_subjective_language,
    check_unfalsifiable_claims,
    check_missing_quantification,
    check_synthetic_evidence_limits,
    run_all_critics,
)


def test_check_subjective_language():
    """Test detection of subjective language."""
    content = {
        "description": "This is an amazing opportunity",
        "details": {"impact": "Revolutionary change expected"}
    }
    
    results = check_subjective_language(content)
    
    assert len(results) >= 2
    assert any(r.category == "SUBJECTIVE_LANGUAGE" for r in results)


def test_check_unfalsifiable_claims():
    """Test detection of unfalsifiable claims."""
    content = {
        "claim": "Everyone needs this product",
        "outcome": "This will definitely succeed"
    }
    
    results = check_unfalsifiable_claims(content)
    
    assert len(results) >= 2
    assert any(r.category == "UNFALSIFIABLE_CLAIM" for r in results)
    assert any(r.severity == "HIGH" for r in results)


def test_check_missing_quantification():
    """Test detection of missing quantification."""
    content = {
        "market": "Many users have this problem",
        "comparison": "Our solution is faster than alternatives"
    }
    
    results = check_missing_quantification(content)
    
    assert len(results) >= 2
    assert any(r.category == "MISSING_QUANTIFICATION" for r in results)


def test_check_synthetic_evidence_limits_step_e():
    """Test that Step E gets synthetic evidence warnings."""
    results = check_synthetic_evidence_limits("E")
    
    assert len(results) == 1
    assert results[0].severity == "HIGH"
    assert results[0].category == "SYNTHETIC_EVIDENCE_LIMIT"


def test_check_synthetic_evidence_limits_step_a():
    """Test that Step A doesn't get synthetic evidence warnings."""
    results = check_synthetic_evidence_limits("A")
    
    assert len(results) == 0


def test_run_all_critics():
    """Test running all critics together."""
    content = {
        "problem": "Many users have huge pain points",
        "solution": "Our product will definitely solve this"
    }
    
    results = run_all_critics(content, "E")
    
    # Should have multiple types of issues
    categories = set(r.category for r in results)
    assert "SUBJECTIVE_LANGUAGE" in categories or "MISSING_QUANTIFICATION" in categories
    assert "SYNTHETIC_EVIDENCE_LIMIT" in categories  # Because step E
