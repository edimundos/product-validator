"""AI run history routes."""

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.deps import DbSession
from app import crud

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/projects/{project_id}/runs", response_class=HTMLResponse)
async def run_history(request: Request, project_id: str, db: DbSession):
    """View all AI runs for a project."""
    project = await crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    runs = await crud.get_project_runs(db, project_id)

    return templates.TemplateResponse(
        "runs.html",
        {
            "request": request,
            "project": project,
            "runs": runs,
        },
    )


@router.get("/projects/{project_id}/runs/{run_id}")
async def view_run(project_id: str, run_id: str, db: DbSession):
    """View a specific AI run's raw data."""
    run = await crud.get_ai_run(db, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.project_id != project_id:
        raise HTTPException(status_code=404, detail="Run not found for this project")

    return {
        "id": run.id,
        "step_code": run.step_code,
        "subcall_code": run.subcall_code,
        "model_provider": run.model_provider,
        "model_name": run.model_name,
        "prompt_text": run.prompt_text,
        "raw_response_text": run.raw_response_text,
        "input_sanitized_json": run.input_sanitized_json,
        "created_at": run.created_at.isoformat(),
        "conversation_id": run.conversation_id,
        "error_message": run.error_message,
    }
