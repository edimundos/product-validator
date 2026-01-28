"""PDF generation routes."""

import io
from datetime import datetime

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.deps import DbSession
from app import crud
from app.services.report_generator import generate_final_memo, get_report_sections, get_qa_summary
from app.pdf.build import build_pdf

router = APIRouter()


@router.get("/projects/{project_id}/pdf")
async def generate_pdf(project_id: str, db: DbSession):
    """Generate and download the PDF report."""
    project = await crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Generate memo and sections
    memo = await generate_final_memo(db, project_id)
    sections = await get_report_sections(db, project_id)
    qa_summary = await get_qa_summary(db, project_id)

    # Build PDF
    pdf_buffer = build_pdf(project, memo, sections, qa_summary)

    # Generate filename
    filename = f"validator_ai_{project.name[:30]}_{datetime.now().strftime('%Y%m%d')}.pdf"
    filename = filename.replace(" ", "_").replace("/", "_")

    return StreamingResponse(
        io.BytesIO(pdf_buffer),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.get("/projects/{project_id}/pdf/preview")
async def preview_pdf_data(project_id: str, db: DbSession):
    """Preview PDF data as JSON (for debugging)."""
    project = await crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    memo = await generate_final_memo(db, project_id)
    sections = await get_report_sections(db, project_id)
    qa_summary = await get_qa_summary(db, project_id)

    return {
        "project_name": project.name,
        "memo": memo,
        "sections": sections,
        "qa_summary": qa_summary,
    }
