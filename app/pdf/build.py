"""PDF build assembly."""

import io
from datetime import datetime
from typing import Any

from reportlab.platypus import SimpleDocTemplate, Spacer, PageBreak
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

from app.models import Project
from app.pdf.sections import (
    build_cover_section,
    build_executive_summary,
    build_step_section,
    build_qa_summary_section,
)


def build_pdf(
    project: Project,
    memo: dict[str, Any],
    sections: list[dict[str, Any]],
    qa_summary: dict[str, Any],
) -> bytes:
    """
    Build the complete PDF report.

    Args:
        project: The project
        memo: Final viability memo
        sections: List of step sections
        qa_summary: QA flags summary

    Returns:
        PDF bytes
    """
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    elements = []

    # Cover page
    decision = memo.get("decision", "UNCLEAR")
    elements.extend(build_cover_section(project.name, decision))
    elements.append(PageBreak())

    # Executive Summary
    elements.extend(build_executive_summary(memo))
    elements.append(PageBreak())

    # Step sections
    for section in sections:
        elements.extend(build_step_section(section))
        elements.append(Spacer(1, 0.3 * inch))

    # Appendix
    elements.append(PageBreak())
    elements.extend(build_qa_summary_section(qa_summary))

    # Build PDF
    doc.build(elements)

    buffer.seek(0)
    return buffer.read()


def build_pdf_to_file(
    project: Project,
    memo: dict[str, Any],
    sections: list[dict[str, Any]],
    qa_summary: dict[str, Any],
    output_path: str,
) -> None:
    """Build PDF and save to file."""
    pdf_bytes = build_pdf(project, memo, sections, qa_summary)
    with open(output_path, "wb") as f:
        f.write(pdf_bytes)
