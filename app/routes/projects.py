"""Project routes."""

from fastapi import APIRouter, Request, HTTPException, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.deps import DbSession
from app import crud
from app.config import STEP_DEFINITIONS, STEP_ORDER
from app.schemas import ProjectCreate

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request, db: DbSession):
    """Project list page."""
    projects = await crud.list_projects(db)
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "projects": projects,
        },
    )


@router.post("/projects")
async def create_project(db: DbSession, name: str = Form(...)):
    """Create a new project."""
    new_project = await crud.create_project(db, name)
    return RedirectResponse(
        url=f"/projects/{new_project.id}",
        status_code=303,
    )


@router.post("/projects/demo")
async def create_demo_project(db: DbSession):
    """Create a demo project with pre-filled data."""
    from app.services.seed_demo import seed_demo_project
    project_id = await seed_demo_project()
    return RedirectResponse(
        url=f"/projects/{project_id}",
        status_code=303,
    )


@router.get("/projects/{project_id}", response_class=HTMLResponse)
async def project_overview(request: Request, project_id: str, db: DbSession):
    """Project overview with step navigation."""
    project = await crud.get_project_with_steps(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Build step summaries
    steps = []
    for step_code in STEP_ORDER:
        step_def = STEP_DEFINITIONS[step_code]
        step = next((s for s in project.steps if s.code == step_code), None)
        steps.append({
            "code": step_code,
            "title": step_def["title"],
            "status": step.status if step else "NOT_STARTED",
        })

    return templates.TemplateResponse(
        "project.html",
        {
            "request": request,
            "project": project,
            "steps": steps,
            "current_step": None,
        },
    )


@router.delete("/projects/{project_id}")
async def delete_project(project_id: str, db: DbSession):
    """Delete a project."""
    deleted = await crud.delete_project(db, project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "deleted"}
