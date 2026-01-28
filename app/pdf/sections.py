"""PDF section builders."""

from typing import Any

from reportlab.platypus import Paragraph, Table, Spacer
from reportlab.lib import colors
from reportlab.lib.units import inch

from app.pdf.styles import get_styles, TABLE_STYLE


def build_cover_section(project_name: str, decision: str = "UNCLEAR") -> list:
    """Build PDF cover section."""
    styles = get_styles()
    elements = []

    elements.append(Spacer(1, 2 * inch))
    elements.append(Paragraph(project_name, styles["CustomTitle"]))
    elements.append(Paragraph("Product Viability Report", styles["SubsectionHeading"]))
    elements.append(Spacer(1, 0.5 * inch))

    # Confidence label
    elements.append(
        Paragraph(
            "⚠️ SYNTHETIC-EVIDENCE ONLY: All persona interviews were AI-generated. "
            "Cannot validate demand, market size, or willingness-to-pay.",
            styles["WarningText"],
        )
    )

    elements.append(Spacer(1, 0.5 * inch))

    # Decision badge
    decision_color = {
        "NOT_VIABLE": "#dc2626",
        "UNCLEAR": "#d97706",
        "PROCEED_TO_NEXT_TEST": "#16a34a",
    }.get(decision, "#6b7280")

    elements.append(
        Paragraph(
            f'<font color="{decision_color}"><b>Decision: {decision.replace("_", " ")}</b></font>',
            styles["Decision"],
        )
    )

    return elements


def build_executive_summary(memo: dict[str, Any]) -> list:
    """Build executive summary section."""
    styles = get_styles()
    elements = []

    elements.append(Paragraph("Executive Summary", styles["SectionHeading"]))

    # Summary text
    if "executive_summary" in memo:
        elements.append(Paragraph(memo["executive_summary"], styles["BodyText"]))
    elif "summary" in memo:
        elements.append(Paragraph(memo["summary"], styles["BodyText"]))

    # Evidence points
    if "evidence_points" in memo and memo["evidence_points"]:
        elements.append(Paragraph("Key Evidence", styles["SubsectionHeading"]))
        for point in memo["evidence_points"][:5]:
            if isinstance(point, dict):
                content = point.get("content", str(point))
                tag = point.get("tag", "UNKNOWN")
            else:
                content = str(point)
                tag = "UNKNOWN"
            elements.append(
                Paragraph(f"• {content} <font size=7 color='#6b7280'>[{tag}]</font>", styles["BodyText"])
            )

    # Risks
    if "risks_unknowns" in memo and memo["risks_unknowns"]:
        elements.append(Paragraph("Risks & Unknowns", styles["SubsectionHeading"]))
        for risk in memo["risks_unknowns"][:5]:
            elements.append(Paragraph(f"• {risk}", styles["BodyText"]))

    # Next tests
    if "next_tests" in memo and memo["next_tests"]:
        elements.append(Paragraph("Recommended Next Tests", styles["SubsectionHeading"]))
        for test in memo["next_tests"][:3]:
            elements.append(Paragraph(f"• {test}", styles["BodyText"]))

    return elements


def build_step_section(section: dict[str, Any]) -> list:
    """Build a section for a single step."""
    styles = get_styles()
    elements = []

    elements.append(
        Paragraph(f"Step {section['step_code']}: {section['title']}", styles["SectionHeading"])
    )

    # Warning if applicable
    if "warning" in section:
        elements.append(Paragraph(section["warning"], styles["WarningText"]))
        elements.append(Spacer(1, 0.2 * inch))

    content = section.get("content", {})

    # Render content based on type
    for key, value in content.items():
        if isinstance(value, str):
            elements.append(Paragraph(f"<b>{key.replace('_', ' ').title()}:</b>", styles["BodyText"]))
            elements.append(Paragraph(value, styles["BodyText"]))

        elif isinstance(value, list):
            elements.append(Paragraph(f"<b>{key.replace('_', ' ').title()}:</b>", styles["BodyText"]))
            for item in value[:10]:  # Limit to 10 items
                if isinstance(item, dict):
                    item_text = ", ".join(f"{k}: {v}" for k, v in item.items() if v)
                else:
                    item_text = str(item)
                elements.append(Paragraph(f"• {item_text}", styles["BodyText"]))

        elif isinstance(value, dict):
            elements.append(Paragraph(f"<b>{key.replace('_', ' ').title()}:</b>", styles["BodyText"]))
            for k, v in value.items():
                elements.append(Paragraph(f"• {k}: {v}", styles["BodyText"]))

    return elements


def build_qa_summary_section(qa_summary: dict[str, Any]) -> list:
    """Build QA summary section for appendix."""
    styles = get_styles()
    elements = []

    elements.append(Paragraph("QA Flags Summary", styles["SectionHeading"]))

    # Summary stats
    elements.append(
        Paragraph(
            f"Total Flags: {qa_summary.get('total_flags', 0)} | "
            f"Unresolved HIGH: {qa_summary.get('unresolved_high', 0)} | "
            f"Resolved: {qa_summary.get('resolved', 0)}",
            styles["BodyText"],
        )
    )

    # Category breakdown
    if qa_summary.get("by_category"):
        elements.append(Paragraph("By Category:", styles["SubsectionHeading"]))
        for category, count in qa_summary["by_category"].items():
            elements.append(Paragraph(f"• {category}: {count}", styles["BodyText"]))

    return elements
