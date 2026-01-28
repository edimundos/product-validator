"""Step routes."""

import json
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates

from app.deps import DbSession
from app.db import async_session_maker
from app import crud
from app.config import STEP_DEFINITIONS, STEP_ORDER, StepStatus
from app.schemas import StepInputSave, AIGenerateRequest
from app.services.workflow import WorkflowEngine

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/projects/{project_id}/steps/{step_code}", response_class=HTMLResponse)
async def step_workspace(request: Request, project_id: str, step_code: str, db: DbSession):
    """Step workspace UI."""
    project = await crud.get_project_with_steps(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    step = await crud.get_step(db, project_id, step_code)
    if not step:
        raise HTTPException(status_code=404, detail="Step not found")

    step_def = STEP_DEFINITIONS.get(step_code)
    if not step_def:
        raise HTTPException(status_code=404, detail="Step definition not found")

    # Get latest draft revision
    draft = await crud.get_latest_revision(db, project_id, step_code)

    # Get QA flags
    flags = await crud.get_step_flags(db, project_id, step_code)

    # Get AI runs for this step
    runs = await crud.get_step_runs(db, project_id, step_code)

    # Build step summaries for navigation
    all_steps = []
    for sc in STEP_ORDER:
        sd = STEP_DEFINITIONS[sc]
        s = next((st for st in project.steps if st.code == sc), None)
        all_steps.append({
            "code": sc,
            "title": sd["title"],
            "status": s.status if s else "NOT_STARTED",
        })

    # === NEW: Step locking logic ===
    step_idx = STEP_ORDER.index(step_code)
    step_locked = False
    locked_message = ""
    if step_idx > 0:
        prev_step_code = STEP_ORDER[step_idx - 1]
        prev_step = next((s for s in project.steps if s.code == prev_step_code), None)
        if not prev_step or prev_step.status != StepStatus.APPROVED:
            step_locked = True
            locked_message = f"Complete Step {prev_step_code} first"

    # === NEW: Check if required inputs are filled ===
    inputs_saved = step.required_inputs_json is not None and len(step.required_inputs_json) > 0
    required_inputs = [inp for inp in step_def.get("required_inputs", []) if inp.get("required", False)]
    inputs_complete = True
    if required_inputs and inputs_saved:
        saved_inputs = step.required_inputs_json or {}
        for inp in required_inputs:
            key = inp["key"]
            val = saved_inputs.get(key)
            if val is None or val == "" or (isinstance(val, list) and len(val) == 0):
                inputs_complete = False
                break
    elif required_inputs and not inputs_saved:
        inputs_complete = False

    # For steps with no required inputs (config_only, minimal with defaults), always allow AI
    input_type = step_def.get("input_type", "manual")
    if input_type in ("config_only", "none"):
        inputs_complete = True
    elif input_type == "minimal" and not required_inputs:
        inputs_complete = True

    # === NEW: Button visibility logic ===
    has_high_flags = any(f.severity == "HIGH" and not f.resolved for f in flags)
    
    show_ai_draft = not step_locked and inputs_complete
    show_ai_critique = not step_locked and draft is not None
    show_approve = not step_locked and draft is not None and not has_high_flags
    can_approve = show_approve
    
    # Determine current phase for guidance
    if step_locked:
        current_phase = "locked"
    elif not inputs_complete:
        current_phase = "needs_input"
    elif draft is None:
        current_phase = "ready_to_draft"
    elif not any(r for r in runs if "critic" in r.subcall_code.lower() or "critique" in r.subcall_code.lower()):
        current_phase = "needs_critique"
    elif has_high_flags:
        current_phase = "needs_fixes"
    elif step.status == StepStatus.APPROVED:
        current_phase = "approved"
    else:
        current_phase = "ready_to_approve"

    # Check if can go next
    can_next = step.status == StepStatus.APPROVED and step_idx < len(STEP_ORDER) - 1

    return templates.TemplateResponse(
        "step.html",
        {
            "request": request,
            "project": project,
            "step": step,
            "step_def": step_def,
            "steps": all_steps,
            "current_step": step_code,
            "draft": draft,
            "flags": flags,
            "runs": runs[:5],
            "can_approve": can_approve,
            "can_next": can_next,
            "next_step": STEP_ORDER[step_idx + 1] if can_next else None,
            # NEW context variables
            "step_locked": step_locked,
            "locked_message": locked_message,
            "inputs_complete": inputs_complete,
            "show_ai_draft": show_ai_draft,
            "show_ai_critique": show_ai_critique,
            "show_approve": show_approve,
            "current_phase": current_phase,
            "input_type": input_type,
        },
    )


@router.post("/projects/{project_id}/steps/{step_code}/save-inputs")
async def save_step_inputs(
    project_id: str,
    step_code: str,
    data: StepInputSave,
    db: DbSession,
):
    """Save step inputs."""
    step = await crud.update_step_inputs(db, project_id, step_code, data.inputs)
    if not step:
        raise HTTPException(status_code=404, detail="Step not found")
    return {"status": "saved", "step_status": step.status}


@router.get("/projects/{project_id}/steps/{step_code}/ai-draft")
async def run_ai_draft(
    project_id: str,
    step_code: str,
    db: DbSession,
    regenerate_only: bool = False,
):
    """Run AI draft generation with SSE progress."""

    async def generate():
        async with async_session_maker() as session:
            engine = WorkflowEngine(session, project_id)
            async for progress in engine.run_draft_generation(step_code, regenerate_only):
                yield progress.to_sse()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/projects/{project_id}/steps/{step_code}/ai-critique")
async def run_ai_critique(
    project_id: str,
    step_code: str,
    db: DbSession,
):
    """Run AI critique with SSE progress."""

    async def generate():
        async with async_session_maker() as session:
            engine = WorkflowEngine(session, project_id)
            async for progress in engine.run_critique(step_code):
                yield progress.to_sse()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.post("/projects/{project_id}/steps/{step_code}/approve")
async def approve_step(project_id: str, step_code: str, db: DbSession):
    """Approve the current step."""
    # Check for unresolved HIGH flags
    has_high = await crud.has_unresolved_high_flags(db, project_id, step_code)
    if has_high:
        raise HTTPException(
            status_code=400,
            detail="Cannot approve step with unresolved HIGH severity flags",
        )

    # Get latest draft
    draft = await crud.get_latest_revision(db, project_id, step_code)
    if not draft:
        raise HTTPException(status_code=400, detail="No draft to approve")

    # Approve
    step = await crud.approve_step(db, project_id, step_code, draft.id)
    if not step:
        raise HTTPException(status_code=404, detail="Step not found")

    return {"status": "approved", "next_step": get_next_step(step_code)}


@router.post("/projects/{project_id}/steps/{step_code}/save-draft")
async def save_draft(
    project_id: str,
    step_code: str,
    db: DbSession,
    content: dict,
):
    """Save user edits to draft."""
    # Get existing draft
    existing = await crud.get_latest_revision(db, project_id, step_code)
    if existing:
        # Create new revision with user edits
        revision = await crud.create_draft_revision(
            db, project_id, step_code, content, created_by="user"
        )
    else:
        revision = await crud.create_draft_revision(
            db, project_id, step_code, content, created_by="user"
        )

    return {"status": "saved", "revision_id": revision.id}


@router.post("/projects/{project_id}/steps/{step_code}/flags/{flag_id}/resolve")
async def resolve_flag(project_id: str, step_code: str, flag_id: str, db: DbSession):
    """Resolve a QA flag."""
    flag = await crud.resolve_qa_flag(db, flag_id, resolved=True)
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    return {"status": "resolved"}


@router.post("/projects/{project_id}/steps/{step_code}/flags/{flag_id}/unresolve")
async def unresolve_flag(project_id: str, step_code: str, flag_id: str, db: DbSession):
    """Unresolve a QA flag."""
    flag = await crud.resolve_qa_flag(db, flag_id, resolved=False)
    if not flag:
        raise HTTPException(status_code=404, detail="Flag not found")
    return {"status": "unresolved"}


def get_next_step(current_step: str) -> str | None:
    """Get the next step code."""
    try:
        idx = STEP_ORDER.index(current_step)
        if idx < len(STEP_ORDER) - 1:
            return STEP_ORDER[idx + 1]
    except ValueError:
        pass
    return None
