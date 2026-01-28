"""SQLAlchemy models for the Validator AI application."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def generate_uuid() -> str:
    """Generate a new UUID string."""
    return str(uuid.uuid4())


class Project(Base):
    """A product validation project."""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    steps: Mapped[list["Step"]] = relationship(
        "Step", back_populates="project", cascade="all, delete-orphan"
    )
    draft_revisions: Mapped[list["DraftRevision"]] = relationship(
        "DraftRevision", back_populates="project", cascade="all, delete-orphan"
    )
    ai_runs: Mapped[list["AIRun"]] = relationship(
        "AIRun", back_populates="project", cascade="all, delete-orphan"
    )
    qa_flags: Mapped[list["QAFlag"]] = relationship(
        "QAFlag", back_populates="project", cascade="all, delete-orphan"
    )
    evidence_items: Mapped[list["EvidenceItem"]] = relationship(
        "EvidenceItem", back_populates="project", cascade="all, delete-orphan"
    )


class Step(Base):
    """A workflow step within a project."""

    __tablename__ = "steps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(2), nullable=False)  # A, B, C, etc.
    status: Mapped[str] = mapped_column(String(50), default="NOT_STARTED")
    required_inputs_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    canonical_output_revision_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="steps")


class DraftRevision(Base):
    """An editable draft revision of step outputs."""

    __tablename__ = "draft_revisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    step_code: Mapped[str] = mapped_column(String(2), nullable=False)
    content_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_by: Mapped[str] = mapped_column(String(50), default="ai")  # 'ai' or 'user'

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="draft_revisions")


class AIRun(Base):
    """Immutable record of an AI model call."""

    __tablename__ = "ai_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    step_code: Mapped[str] = mapped_column(String(2), nullable=False)
    subcall_code: Mapped[str] = mapped_column(String(50), nullable=False)
    model_provider: Mapped[str] = mapped_column(String(50), nullable=False)  # 'openai' or 'grok'
    model_name: Mapped[str] = mapped_column(String(50), nullable=False)
    input_sanitized_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    prompt_text: Mapped[str] = mapped_column(Text, nullable=False)
    raw_response_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    conversation_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True
    )  # For Grok conversations
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="ai_runs")


class QAFlag(Base):
    """A quality assurance flag raised during critique."""

    __tablename__ = "qa_flags"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    step_code: Mapped[str] = mapped_column(String(2), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # LOW, MEDIUM, HIGH
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    field_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="qa_flags")


class EvidenceItem(Base):
    """A piece of evidence with source tagging."""

    __tablename__ = "evidence_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    project_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    evidence_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # USER_INPUT, SYNTHETIC_EVIDENCE, INFERENCE, UNKNOWN
    source_ref: Mapped[str] = mapped_column(String(255), nullable=False)  # Step code or run ID
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tags_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="evidence_items")
