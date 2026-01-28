"""Pydantic schemas for request/response validation."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ============================================================================
# Project Schemas
# ============================================================================


class ProjectCreate(BaseModel):
    """Schema for creating a new project."""

    name: str = Field(..., min_length=1, max_length=255)


class ProjectResponse(BaseModel):
    """Schema for project responses."""

    id: str
    name: str
    created_at: datetime
    updated_at: datetime


class ProjectWithSteps(ProjectResponse):
    """Project with step summaries."""

    steps: list["StepSummary"] = []


# ============================================================================
# Step Schemas
# ============================================================================


class StepSummary(BaseModel):
    """Summary of a step for navigation."""

    code: str
    title: str
    status: str


class StepDetail(BaseModel):
    """Full step details for the workspace UI."""

    id: str
    code: str
    title: str
    status: str
    required_inputs: list[dict[str, Any]]
    required_inputs_json: dict[str, Any] | None
    canonical_output_revision_id: str | None
    outputs: list[str]


class StepInputSave(BaseModel):
    """Schema for saving step inputs."""

    inputs: dict[str, Any]


# ============================================================================
# Draft Revision Schemas
# ============================================================================


class DraftRevisionResponse(BaseModel):
    """Schema for draft revision responses."""

    id: str
    step_code: str
    content_json: dict[str, Any]
    created_at: datetime
    created_by: str


class DraftRevisionUpdate(BaseModel):
    """Schema for updating a draft revision."""

    content_json: dict[str, Any]


# ============================================================================
# AI Run Schemas
# ============================================================================


class AIRunResponse(BaseModel):
    """Schema for AI run responses."""

    id: str
    step_code: str
    subcall_code: str
    model_provider: str
    model_name: str
    prompt_text: str
    raw_response_text: str
    created_at: datetime
    error_message: str | None = None


class AIRunSummary(BaseModel):
    """Summary of an AI run for lists."""

    id: str
    step_code: str
    subcall_code: str
    model_provider: str
    model_name: str
    created_at: datetime
    has_error: bool = False


# ============================================================================
# QA Flag Schemas
# ============================================================================


class QAFlagResponse(BaseModel):
    """Schema for QA flag responses."""

    id: str
    step_code: str
    severity: str
    category: str
    message: str
    field_path: str | None
    created_at: datetime
    resolved: bool


class QAFlagCreate(BaseModel):
    """Schema for creating QA flags."""

    step_code: str
    severity: str = Field(..., pattern="^(LOW|MEDIUM|HIGH)$")
    category: str
    message: str
    field_path: str | None = None


class QAFlagResolve(BaseModel):
    """Schema for resolving a QA flag."""

    resolved: bool = True


# ============================================================================
# Evidence Schemas
# ============================================================================


class EvidenceItemResponse(BaseModel):
    """Schema for evidence item responses."""

    id: str
    evidence_type: str
    source_ref: str
    content: str
    tags_json: list[str]
    created_at: datetime


# ============================================================================
# Workflow Schemas
# ============================================================================


class WorkflowProgress(BaseModel):
    """Progress event for SSE."""

    event: str  # started, subcall_started, subcall_finished, finished, error
    step_code: str
    subcall_code: str | None = None
    message: str
    progress_percent: int = 0


class AIGenerateRequest(BaseModel):
    """Request to generate AI draft or critique."""

    regenerate_only: list[str] | None = None  # Specific subcalls to regenerate


# ============================================================================
# PDF Schemas
# ============================================================================


class PDFGenerateRequest(BaseModel):
    """Request to generate PDF."""

    include_appendix: bool = True
    include_raw_runs: bool = False


# ============================================================================
# Viability Decision
# ============================================================================


class ViabilityDecision(BaseModel):
    """Final viability decision."""

    decision: str = Field(..., pattern="^(NOT_VIABLE|UNCLEAR|PROCEED_TO_NEXT_TEST)$")
    evidence_points: list[dict[str, str]]  # {content, tag}
    risks_unknowns: list[str]
    next_tests: list[str]
    synthetic_limitations_acknowledged: bool = False
