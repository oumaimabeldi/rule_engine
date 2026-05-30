"""create agent_traces table

Revision ID: fb92ddc7dbda
Revises: 5ea49bb9d7c9
Create Date: 2026-05-02 22:44:56.214884

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'fb92ddc7dbda'
down_revision: Union[str, None] = '5ea49bb9d7c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ============================================================
    # Table agent_traces
    # (pas d'ENUM cette fois, donc pas de bloc DO $$)
    # ============================================================
    op.create_table(
        'agent_traces',
        sa.Column('client_file_id', sa.Integer(), nullable=False),
        sa.Column('agent_version', sa.String(length=50), nullable=False),
        sa.Column('nodes_called', sa.JSON(), nullable=False),
        sa.Column('tools_used', sa.JSON(), nullable=False),
        sa.Column('llm_calls_count', sa.Integer(), nullable=False),
        sa.Column('total_tokens_used', sa.Integer(), nullable=True),
        sa.Column('final_decision', sa.String(length=50), nullable=True),
        sa.Column('reasoning', sa.String(length=3000), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('escalated_to_human', sa.Boolean(), nullable=False),
        sa.Column('escalation_reason', sa.String(length=500), nullable=True),
        sa.Column('duration_ms', sa.Integer(), nullable=False),
        sa.Column('error', sa.String(length=2000), nullable=True),
        sa.Column('trace_metadata', sa.JSON(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['client_file_id'], ['client_files.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_agent_traces_agent_version'), 'agent_traces', ['agent_version'], unique=False)
    op.create_index(op.f('ix_agent_traces_client_file_id'), 'agent_traces', ['client_file_id'], unique=False)
    op.create_index(op.f('ix_agent_traces_escalated_to_human'), 'agent_traces', ['escalated_to_human'], unique=False)
    op.create_index(op.f('ix_agent_traces_final_decision'), 'agent_traces', ['final_decision'], unique=False)
    op.create_index(op.f('ix_agent_traces_id'), 'agent_traces', ['id'], unique=False)
    op.create_index('ix_agent_traces_version_escalated', 'agent_traces', ['agent_version', 'escalated_to_human'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_agent_traces_version_escalated', table_name='agent_traces')
    op.drop_index(op.f('ix_agent_traces_id'), table_name='agent_traces')
    op.drop_index(op.f('ix_agent_traces_final_decision'), table_name='agent_traces')
    op.drop_index(op.f('ix_agent_traces_escalated_to_human'), table_name='agent_traces')
    op.drop_index(op.f('ix_agent_traces_client_file_id'), table_name='agent_traces')
    op.drop_index(op.f('ix_agent_traces_agent_version'), table_name='agent_traces')
    op.drop_table('agent_traces')