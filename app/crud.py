"""CRUD operations for database models."""

from typing import Any
from datetime import datetime

from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Project, Step, DraftRevision, AIRun, QAFlag, EvidenceItem
from app.config import STEP_DEFINITIONS, STEP_ORDER, StepStatus


# ============================================================================
# Project CRUD
# ============================================================================


async def create_project(db: AsyncSession, name: str) -> Project:
    """Create a new project with all steps initialized."""
    project = Project(name=name)
    db.add(project)
    await db.flush()

    # Create steps A-L
    for step_code in STEP_ORDER:
        step_def = STEP_DEFINITIONS[step_code]
        step = Step(
            project_id=project.id,
            code=step_code,
            status=StepStatus.NOT_STARTED if step_code != "A" else StepStatus.NEEDS_INPUT,
        )
        db.add(step)

    await db.commit()
    await db.refresh(project)
    return project


async def get_project(db: AsyncSession, project_id: str) -> Project | None:
    """Get a project by ID."""
    result = await db.execute(select(Project).where(Project.id == project_id))
    return result.scalar_one_or_none()


async def get_project_with_steps(db: AsyncSession, project_id: str) -> Project | None:
    """Get a project with all steps loaded."""
    result = await db.execute(
        select(Project)
        .where(Project.id == project_id)
        .options(selectinload(Project.steps))
    )
    return result.scalar_one_or_none()


async def list_projects(db: AsyncSession) -> list[Project]:
    """List all projects."""
    result = await db.execute(
        select(Project).order_by(Project.updated_at.desc())
    )
    return list(result.scalars().all())


async def delete_project(db: AsyncSession, project_id: str) -> bool:
    """Delete a project and all related data."""
    result = await db.execute(delete(Project).where(Project.id == project_id))
    await db.commit()
    return result.rowcount > 0


# ============================================================================
# Step CRUD
# ============================================================================


async def get_step(db: AsyncSession, project_id: str, step_code: str) -> Step | None:
    """Get a step by project ID and code."""
    result = await db.execute(
        select(Step).where(Step.project_id == project_id, Step.code == step_code)
    )
    return result.scalar_one_or_none()


async def get_project_steps(db: AsyncSession, project_id: str) -> list[Step]:
    """Get all steps for a project."""
    result = await db.execute(
        select(Step).where(Step.project_id == project_id).order_by(Step.code)
    )
    return list(result.scalars().all())


async def update_step_inputs(
    db: AsyncSession, project_id: str, step_code: str, inputs: dict[str, Any]
) -> Step | None:
    """Update the required inputs for a step."""
    step = await get_step(db, project_id, step_code)
    if step:
        step.required_inputs_json = inputs
        step.status = StepStatus.READY_TO_DRAFT
        step.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(step)
    return step


async def update_step_status(
    db: AsyncSession, project_id: str, step_code: str, status: str
) -> Step | None:
    """Update the status of a step."""
    step = await get_step(db, project_id, step_code)
    if step:
        step.status = status
        step.updated_at = datetime.utcnow()
        await db.commit()
        await db.refresh(step)
    return step


async def approve_step(
    db: AsyncSession, project_id: str, step_code: str, revision_id: str
) -> Step | None:
    """Approve a step by setting its canonical output revision."""
    step = await get_step(db, project_id, step_code)
    if step:
        step.canonical_output_revision_id = revision_id
        step.status = StepStatus.APPROVED
        step.updated_at = datetime.utcnow()

        # Unlock next step
        step_idx = STEP_ORDER.index(step_code)
        if step_idx < len(STEP_ORDER) - 1:
            next_step_code = STEP_ORDER[step_idx + 1]
            next_step = await get_step(db, project_id, next_step_code)
            if next_step and next_step.status == StepStatus.NOT_STARTED:
                next_step.status = StepStatus.NEEDS_INPUT
                next_step.updated_at = datetime.utcnow()

        await db.commit()
        await db.refresh(step)
    return step


# ============================================================================
# Draft Revision CRUD
# ============================================================================


async def create_draft_revision(
    db: AsyncSession,
    project_id: str,
    step_code: str,
    content_json: dict[str, Any],
    created_by: str = "ai",
) -> DraftRevision:
    """Create a new draft revision."""
    revision = DraftRevision(
        project_id=project_id,
        step_code=step_code,
        content_json=content_json,
        created_by=created_by,
    )
    db.add(revision)
    await db.commit()
    await db.refresh(revision)
    return revision


async def get_draft_revision(db: AsyncSession, revision_id: str) -> DraftRevision | None:
    """Get a draft revision by ID."""
    result = await db.execute(
        select(DraftRevision).where(DraftRevision.id == revision_id)
    )
    return result.scalar_one_or_none()


async def get_step_revisions(
    db: AsyncSession, project_id: str, step_code: str
) -> list[DraftRevision]:
    """Get all revisions for a step."""
    result = await db.execute(
        select(DraftRevision)
        .where(DraftRevision.project_id == project_id, DraftRevision.step_code == step_code)
        .order_by(DraftRevision.created_at.desc())
    )
    return list(result.scalars().all())


async def get_latest_revision(
    db: AsyncSession, project_id: str, step_code: str
) -> DraftRevision | None:
    """Get the most recent revision for a step."""
    result = await db.execute(
        select(DraftRevision)
        .where(DraftRevision.project_id == project_id, DraftRevision.step_code == step_code)
        .order_by(DraftRevision.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def update_draft_revision(
    db: AsyncSession, revision_id: str, content_json: dict[str, Any]
) -> DraftRevision | None:
    """Update a draft revision (creates a new revision - revisions are immutable)."""
    existing = await get_draft_revision(db, revision_id)
    if existing:
        # Create new revision with updated content
        return await create_draft_revision(
            db,
            existing.project_id,
            existing.step_code,
            content_json,
            created_by="user",
        )
    return None


# ============================================================================
# AI Run CRUD
# ============================================================================


async def create_ai_run(
    db: AsyncSession,
    project_id: str,
    step_code: str,
    subcall_code: str,
    model_provider: str,
    model_name: str,
    input_sanitized_json: dict[str, Any],
    prompt_text: str,
    raw_response_text: str,
    conversation_id: str | None = None,
    error_message: str | None = None,
) -> AIRun:
    """Create an immutable AI run record."""
    run = AIRun(
        project_id=project_id,
        step_code=step_code,
        subcall_code=subcall_code,
        model_provider=model_provider,
        model_name=model_name,
        input_sanitized_json=input_sanitized_json,
        prompt_text=prompt_text,
        raw_response_text=raw_response_text,
        conversation_id=conversation_id,
        error_message=error_message,
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)
    return run


async def get_ai_run(db: AsyncSession, run_id: str) -> AIRun | None:
    """Get an AI run by ID."""
    result = await db.execute(select(AIRun).where(AIRun.id == run_id))
    return result.scalar_one_or_none()


async def get_project_runs(db: AsyncSession, project_id: str) -> list[AIRun]:
    """Get all AI runs for a project."""
    result = await db.execute(
        select(AIRun)
        .where(AIRun.project_id == project_id)
        .order_by(AIRun.created_at.desc())
    )
    return list(result.scalars().all())


async def get_step_runs(db: AsyncSession, project_id: str, step_code: str) -> list[AIRun]:
    """Get all AI runs for a step."""
    result = await db.execute(
        select(AIRun)
        .where(AIRun.project_id == project_id, AIRun.step_code == step_code)
        .order_by(AIRun.created_at.desc())
    )
    return list(result.scalars().all())


# ============================================================================
# QA Flag CRUD
# ============================================================================


async def create_qa_flag(
    db: AsyncSession,
    project_id: str,
    step_code: str,
    severity: str,
    category: str,
    message: str,
    field_path: str | None = None,
) -> QAFlag:
    """Create a QA flag."""
    flag = QAFlag(
        project_id=project_id,
        step_code=step_code,
        severity=severity,
        category=category,
        message=message,
        field_path=field_path,
    )
    db.add(flag)
    await db.commit()
    await db.refresh(flag)
    return flag


async def get_step_flags(
    db: AsyncSession, project_id: str, step_code: str, unresolved_only: bool = False
) -> list[QAFlag]:
    """Get QA flags for a step."""
    query = select(QAFlag).where(
        QAFlag.project_id == project_id, QAFlag.step_code == step_code
    )
    if unresolved_only:
        query = query.where(QAFlag.resolved == False)
    query = query.order_by(QAFlag.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


async def resolve_qa_flag(db: AsyncSession, flag_id: str, resolved: bool = True) -> QAFlag | None:
    """Resolve or unresolve a QA flag."""
    result = await db.execute(select(QAFlag).where(QAFlag.id == flag_id))
    flag = result.scalar_one_or_none()
    if flag:
        flag.resolved = resolved
        await db.commit()
        await db.refresh(flag)
    return flag


async def clear_step_flags(db: AsyncSession, project_id: str, step_code: str) -> int:
    """Clear all flags for a step (used before regenerating critique)."""
    result = await db.execute(
        delete(QAFlag).where(
            QAFlag.project_id == project_id, QAFlag.step_code == step_code
        )
    )
    await db.commit()
    return result.rowcount


async def has_unresolved_high_flags(db: AsyncSession, project_id: str, step_code: str) -> bool:
    """Check if step has any unresolved HIGH severity flags."""
    result = await db.execute(
        select(QAFlag).where(
            QAFlag.project_id == project_id,
            QAFlag.step_code == step_code,
            QAFlag.severity == "HIGH",
            QAFlag.resolved == False,
        ).limit(1)
    )
    return result.scalar_one_or_none() is not None


# ============================================================================
# Evidence Item CRUD
# ============================================================================


async def create_evidence_item(
    db: AsyncSession,
    project_id: str,
    evidence_type: str,
    source_ref: str,
    content: str,
    tags: list[str] | None = None,
) -> EvidenceItem:
    """Create an evidence item."""
    item = EvidenceItem(
        project_id=project_id,
        evidence_type=evidence_type,
        source_ref=source_ref,
        content=content,
        tags_json=tags or [],
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


async def get_project_evidence(
    db: AsyncSession, project_id: str, evidence_type: str | None = None
) -> list[EvidenceItem]:
    """Get evidence items for a project."""
    query = select(EvidenceItem).where(EvidenceItem.project_id == project_id)
    if evidence_type:
        query = query.where(EvidenceItem.evidence_type == evidence_type)
    query = query.order_by(EvidenceItem.created_at.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


# ============================================================================
# Canonical Output Helpers
# ============================================================================


async def get_canonical_output(
    db: AsyncSession, project_id: str, step_code: str
) -> dict[str, Any] | None:
    """Get the canonical output content for a step."""
    step = await get_step(db, project_id, step_code)
    if step and step.canonical_output_revision_id:
        revision = await get_draft_revision(db, step.canonical_output_revision_id)
        if revision:
            return revision.content_json
    return None


async def get_all_canonical_outputs(db: AsyncSession, project_id: str) -> dict[str, dict[str, Any]]:
    """Get all canonical outputs for a project, keyed by step code."""
    outputs = {}
    for step_code in STEP_ORDER:
        output = await get_canonical_output(db, project_id, step_code)
        if output:
            outputs[step_code] = output
    return outputs
