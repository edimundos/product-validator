"""FastAPI dependency injection."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.models import Project
from app import crud


async def get_project_or_404(
    project_id: str,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> Project:
    """Get a project or raise 404."""
    project = await crud.get_project(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


# Type aliases for common dependencies
DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentProject = Annotated[Project, Depends(get_project_or_404)]
