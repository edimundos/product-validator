"""Initial migration

Revision ID: 001
Revises: 
Create Date: 2026-01-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create projects table
    op.create_table(
        'projects',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
    )

    # Create steps table
    op.create_table(
        'steps',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('project_id', sa.String(36), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.String(2), nullable=False),
        sa.Column('status', sa.String(50), nullable=True),
        sa.Column('required_inputs_json', sa.JSON(), nullable=True),
        sa.Column('canonical_output_revision_id', sa.String(36), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
    )

    # Create draft_revisions table
    op.create_table(
        'draft_revisions',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('project_id', sa.String(36), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('step_code', sa.String(2), nullable=False),
        sa.Column('content_json', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('created_by', sa.String(50), nullable=True),
    )

    # Create ai_runs table
    op.create_table(
        'ai_runs',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('project_id', sa.String(36), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('step_code', sa.String(2), nullable=False),
        sa.Column('subcall_code', sa.String(50), nullable=False),
        sa.Column('model_provider', sa.String(50), nullable=False),
        sa.Column('model_name', sa.String(50), nullable=False),
        sa.Column('input_sanitized_json', sa.JSON(), nullable=False),
        sa.Column('prompt_text', sa.Text(), nullable=False),
        sa.Column('raw_response_text', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('conversation_id', sa.String(36), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
    )

    # Create qa_flags table
    op.create_table(
        'qa_flags',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('project_id', sa.String(36), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('step_code', sa.String(2), nullable=False),
        sa.Column('severity', sa.String(20), nullable=False),
        sa.Column('category', sa.String(100), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('field_path', sa.String(255), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.Column('resolved', sa.Boolean(), nullable=True),
    )

    # Create evidence_items table
    op.create_table(
        'evidence_items',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('project_id', sa.String(36), sa.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False),
        sa.Column('evidence_type', sa.String(50), nullable=False),
        sa.Column('source_ref', sa.String(255), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('tags_json', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table('evidence_items')
    op.drop_table('qa_flags')
    op.drop_table('ai_runs')
    op.drop_table('draft_revisions')
    op.drop_table('steps')
    op.drop_table('projects')
