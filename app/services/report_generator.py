"""Report generator for final viability memo."""

import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.config import STEP_ORDER, EvidenceTag
from app.services.ai_clients import get_openai_client
from app.services.prompt_renderer import render_prompt


async def generate_final_memo(db: AsyncSession, project_id: str) -> dict[str, Any]:
    """
    Generate the final viability memo from all canonical step outputs.

    Args:
        db: Database session
        project_id: Project ID

    Returns:
        Final memo content
    """
    # Get all canonical outputs
    canonical = await crud.get_all_canonical_outputs(db, project_id)

    # Get project info
    project = await crud.get_project(db, project_id)
    if not project:
        raise ValueError("Project not found")

    # Build inputs for memo template
    inputs = {
        "project_name": project.name,
        "canonical_outputs": canonical,
    }

    # Render prompt
    prompt, _ = render_prompt("final_viability_memo.md", inputs)

    # Call AI
    client = get_openai_client()
    response, _ = await client.complete(prompt)

    # Try to parse as JSON
    try:
        memo = json.loads(response)
    except json.JSONDecodeError:
        # Create structured memo from text
        memo = {
            "decision": "UNCLEAR",
            "executive_summary": response,
            "evidence_points": [],
            "risks_unknowns": [],
            "next_tests": [],
            "synthetic_limitations": "All persona interviews were AI-generated (synthetic). Cannot validate demand, market size, or willingness-to-pay.",
        }

    # Add metadata
    memo["project_name"] = project.name
    memo["generated_at"] = str(project.updated_at)
    memo["canonical_steps"] = list(canonical.keys())

    return memo


async def get_report_sections(db: AsyncSession, project_id: str) -> list[dict[str, Any]]:
    """
    Get all report sections from canonical outputs.

    Args:
        db: Database session
        project_id: Project ID

    Returns:
        List of report sections
    """
    sections = []
    canonical = await crud.get_all_canonical_outputs(db, project_id)

    section_config = {
        "A": {"title": "Problem Definition", "key_fields": ["problem_statement"]},
        "B": {"title": "Solution + Features", "key_fields": ["feature_mechanism_table", "failure_modes"]},
        "C": {"title": "Personas", "key_fields": ["personas_9"]},
        "D": {"title": "Interview Questions", "key_fields": ["mom_test_questions"]},
        "E": {"title": "Interview Findings", "key_fields": ["cross_synthesis", "pain_scores"]},
        "F": {"title": "Assumptions & Tests", "key_fields": ["assumptions_table"]},
        "G": {"title": "Purchasing Power & WTP", "key_fields": ["wtp_bounds"]},
        "H": {"title": "Market Sizing", "key_fields": ["market_sizing"]},
        "I": {"title": "Competitors", "key_fields": ["competitor_analysis"]},
        "J": {"title": "Opportunities", "key_fields": ["opportunities"]},
        "K": {"title": "MVP Scope", "key_fields": ["mvp_scope"]},
        "L": {"title": "Experiment Plan", "key_fields": ["experiment_plan"]},
    }

    for step_code in STEP_ORDER:
        if step_code not in canonical:
            continue

        config = section_config.get(step_code, {})
        content = canonical[step_code]

        section = {
            "step_code": step_code,
            "title": config.get("title", f"Step {step_code}"),
            "content": content,
            "key_fields": config.get("key_fields", []),
        }

        # Add synthetic evidence warning for relevant steps
        if step_code in ["E", "G"]:
            section["warning"] = (
                "⚠️ Based on SYNTHETIC evidence only. "
                "Cannot validate demand, market size, or willingness-to-pay."
            )

        sections.append(section)

    return sections


async def get_qa_summary(db: AsyncSession, project_id: str) -> dict[str, Any]:
    """
    Get QA summary across all steps.

    Args:
        db: Database session
        project_id: Project ID

    Returns:
        QA summary
    """
    summary = {
        "total_flags": 0,
        "unresolved_high": 0,
        "unresolved_medium": 0,
        "unresolved_low": 0,
        "resolved": 0,
        "by_category": {},
    }

    for step_code in STEP_ORDER:
        flags = await crud.get_step_flags(db, project_id, step_code)
        for flag in flags:
            summary["total_flags"] += 1
            if flag.resolved:
                summary["resolved"] += 1
            else:
                if flag.severity == "HIGH":
                    summary["unresolved_high"] += 1
                elif flag.severity == "MEDIUM":
                    summary["unresolved_medium"] += 1
                else:
                    summary["unresolved_low"] += 1

            category = flag.category
            if category not in summary["by_category"]:
                summary["by_category"][category] = 0
            summary["by_category"][category] += 1

    return summary


async def get_evidence_summary(db: AsyncSession, project_id: str) -> dict[str, Any]:
    """
    Get evidence summary for the project.

    Args:
        db: Database session
        project_id: Project ID

    Returns:
        Evidence summary
    """
    evidence = await crud.get_project_evidence(db, project_id)

    summary = {
        "total": len(evidence),
        "by_type": {
            EvidenceTag.USER_INPUT: 0,
            EvidenceTag.SYNTHETIC_EVIDENCE: 0,
            EvidenceTag.INFERENCE: 0,
            EvidenceTag.UNKNOWN: 0,
        },
        "items": [],
    }

    for item in evidence:
        summary["by_type"][item.evidence_type] = summary["by_type"].get(item.evidence_type, 0) + 1
        summary["items"].append({
            "type": item.evidence_type,
            "source": item.source_ref,
            "content": item.content[:200] + "..." if len(item.content) > 200 else item.content,
        })

    return summary
