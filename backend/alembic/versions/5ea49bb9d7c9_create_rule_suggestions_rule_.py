"""create rule_suggestions, rule_modifications, ml_model_versions tables

Revision ID: 5ea49bb9d7c9
Revises: c6e62091aac1
Create Date: 2026-05-02 22:33:36.409607

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '5ea49bb9d7c9'
down_revision: Union[str, None] = 'c6e62091aac1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ============================================================
    # Étape 1 : Créer les types ENUM (idempotent, anti-bug Alembic)
    # NOTE : ml_model_type existe déjà (créé par migration 2), on ne le recrée pas
    # ============================================================
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'rule_suggestion_category') THEN
                CREATE TYPE rule_suggestion_category AS ENUM ('VALIDATION', 'ELIGIBILITY', 'CALCULATION', 'ANOMALY', 'SCORING');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'suggestion_status') THEN
                CREATE TYPE suggestion_status AS ENUM ('PENDING', 'APPROVED', 'REJECTED', 'MODIFIED');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'modification_type') THEN
                CREATE TYPE modification_type AS ENUM ('THRESHOLD', 'LOGIC', 'PRIORITY', 'STATUS');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'modification_status') THEN
                CREATE TYPE modification_status AS ENUM ('PENDING', 'APPROVED', 'REJECTED');
            END IF;
        END
        $$;
    """)

    # ============================================================
    # Étape 2 : Table ml_model_versions
    # (réutilise l'ENUM ml_model_type créé en migration 2)
    # ============================================================
    op.create_table(
        'ml_model_versions',
        sa.Column(
            'model_type',
            postgresql.ENUM('SCORING', 'ANOMALY', 'RULE_LEARNING', 'BANK_MATCHING', name='ml_model_type', create_type=False),
            nullable=False
        ),
        sa.Column('version', sa.String(length=50), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('training_dataset_size', sa.Integer(), nullable=True),
        sa.Column('metrics', sa.JSON(), nullable=False),
        sa.Column('hyperparameters', sa.JSON(), nullable=True),
        sa.Column('feature_names', sa.JSON(), nullable=True),
        sa.Column('file_path', sa.String(length=500), nullable=True),
        sa.Column('mlflow_run_id', sa.String(length=100), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('trained_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('trained_by', sa.Integer(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['trained_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ml_model_versions_id'), 'ml_model_versions', ['id'], unique=False)
    op.create_index(op.f('ix_ml_model_versions_is_active'), 'ml_model_versions', ['is_active'], unique=False)
    op.create_index(op.f('ix_ml_model_versions_model_type'), 'ml_model_versions', ['model_type'], unique=False)
    op.create_index('ix_ml_model_versions_type_active', 'ml_model_versions', ['model_type', 'is_active'], unique=False)
    op.create_index(op.f('ix_ml_model_versions_version'), 'ml_model_versions', ['version'], unique=False)

    # ============================================================
    # Étape 3 : Table rule_modifications
    # ============================================================
    op.create_table(
        'rule_modifications',
        sa.Column('rule_id', sa.Integer(), nullable=False),
        sa.Column(
            'modification_type',
            postgresql.ENUM('THRESHOLD', 'LOGIC', 'PRIORITY', 'STATUS', name='modification_type', create_type=False),
            nullable=False
        ),
        sa.Column('current_value', sa.JSON(), nullable=False),
        sa.Column('proposed_value', sa.JSON(), nullable=False),
        sa.Column('reason', sa.String(length=2000), nullable=True),
        sa.Column('expected_impact', sa.JSON(), nullable=True),
        sa.Column('backtest_result', sa.JSON(), nullable=True),
        sa.Column(
            'status',
            postgresql.ENUM('PENDING', 'APPROVED', 'REJECTED', name='modification_status', create_type=False),
            nullable=False
        ),
        sa.Column('reviewed_by', sa.Integer(), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('review_comment', sa.String(length=500), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['reviewed_by'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['rule_id'], ['rules.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_rule_modifications_id'), 'rule_modifications', ['id'], unique=False)
    op.create_index(op.f('ix_rule_modifications_modification_type'), 'rule_modifications', ['modification_type'], unique=False)
    op.create_index(op.f('ix_rule_modifications_rule_id'), 'rule_modifications', ['rule_id'], unique=False)
    op.create_index(op.f('ix_rule_modifications_status'), 'rule_modifications', ['status'], unique=False)

    # ============================================================
    # Étape 4 : Table rule_suggestions
    # ============================================================
    op.create_table(
        'rule_suggestions',
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column(
            'category',
            postgresql.ENUM('VALIDATION', 'ELIGIBILITY', 'CALCULATION', 'ANOMALY', 'SCORING', name='rule_suggestion_category', create_type=False),
            nullable=False
        ),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('suggested_logic', sa.JSON(), nullable=False),
        sa.Column('support', sa.Integer(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False),
        sa.Column('coverage', sa.Float(), nullable=True),
        sa.Column('llm_explanation', sa.String(length=2000), nullable=True),
        sa.Column('backtest_result', sa.JSON(), nullable=True),
        sa.Column('source_model_version', sa.String(length=50), nullable=True),
        sa.Column(
            'status',
            postgresql.ENUM('PENDING', 'APPROVED', 'REJECTED', 'MODIFIED', name='suggestion_status', create_type=False),
            nullable=False
        ),
        sa.Column('reviewed_by', sa.Integer(), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('review_comment', sa.String(length=500), nullable=True),
        sa.Column('linked_rule_id', sa.Integer(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['linked_rule_id'], ['rules.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['reviewed_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_rule_suggestions_category'), 'rule_suggestions', ['category'], unique=False)
    op.create_index(op.f('ix_rule_suggestions_id'), 'rule_suggestions', ['id'], unique=False)
    op.create_index(op.f('ix_rule_suggestions_status'), 'rule_suggestions', ['status'], unique=False)
    op.create_index('ix_rule_suggestions_status_category', 'rule_suggestions', ['status', 'category'], unique=False)


def downgrade() -> None:
    # ============================================================
    # Étape 1 : Supprimer rule_suggestions
    # ============================================================
    op.drop_index('ix_rule_suggestions_status_category', table_name='rule_suggestions')
    op.drop_index(op.f('ix_rule_suggestions_status'), table_name='rule_suggestions')
    op.drop_index(op.f('ix_rule_suggestions_id'), table_name='rule_suggestions')
    op.drop_index(op.f('ix_rule_suggestions_category'), table_name='rule_suggestions')
    op.drop_table('rule_suggestions')

    # ============================================================
    # Étape 2 : Supprimer rule_modifications
    # ============================================================
    op.drop_index(op.f('ix_rule_modifications_status'), table_name='rule_modifications')
    op.drop_index(op.f('ix_rule_modifications_rule_id'), table_name='rule_modifications')
    op.drop_index(op.f('ix_rule_modifications_modification_type'), table_name='rule_modifications')
    op.drop_index(op.f('ix_rule_modifications_id'), table_name='rule_modifications')
    op.drop_table('rule_modifications')

    # ============================================================
    # Étape 3 : Supprimer ml_model_versions
    # ============================================================
    op.drop_index(op.f('ix_ml_model_versions_version'), table_name='ml_model_versions')
    op.drop_index('ix_ml_model_versions_type_active', table_name='ml_model_versions')
    op.drop_index(op.f('ix_ml_model_versions_model_type'), table_name='ml_model_versions')
    op.drop_index(op.f('ix_ml_model_versions_is_active'), table_name='ml_model_versions')
    op.drop_index(op.f('ix_ml_model_versions_id'), table_name='ml_model_versions')
    op.drop_table('ml_model_versions')

    # ============================================================
    # Étape 4 : Supprimer les types ENUM créés par cette migration
    # NOTE : on ne supprime PAS ml_model_type (créé par migration 2)
    # ============================================================
    op.execute("DROP TYPE IF EXISTS suggestion_status;")
    op.execute("DROP TYPE IF EXISTS rule_suggestion_category;")
    op.execute("DROP TYPE IF EXISTS modification_status;")
    op.execute("DROP TYPE IF EXISTS modification_type;")