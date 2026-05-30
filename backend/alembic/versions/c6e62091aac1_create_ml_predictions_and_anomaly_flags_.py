"""create ml_predictions and anomaly_flags tables

Revision ID: c6e62091aac1
Revises: 1a9b1042763d
Create Date: 2026-05-02 22:21:09.848810

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c6e62091aac1'
down_revision: Union[str, None] = '1a9b1042763d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ============================================================
    # Étape 1 : Créer les types ENUM (idempotent, anti-bug Alembic)
    # ============================================================
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'anomaly_type') THEN
                CREATE TYPE anomaly_type AS ENUM ('RDC', 'CROSS_CHECK', 'BEHAVIORAL', 'FINANCIAL');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'anomaly_severity') THEN
                CREATE TYPE anomaly_severity AS ENUM ('LOW', 'MEDIUM', 'HIGH', 'CRITICAL');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'ml_model_type') THEN
                CREATE TYPE ml_model_type AS ENUM ('SCORING', 'ANOMALY', 'RULE_LEARNING', 'BANK_MATCHING');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'scoring_category') THEN
                CREATE TYPE scoring_category AS ENUM ('A', 'B', 'C', 'D');
            END IF;
        END
        $$;
    """)

    # ============================================================
    # Étape 2 : Table anomaly_flags
    # ============================================================
    op.create_table(
        'anomaly_flags',
        sa.Column('client_file_id', sa.Integer(), nullable=False),
        sa.Column(
            'anomaly_type',
            postgresql.ENUM('RDC', 'CROSS_CHECK', 'BEHAVIORAL', 'FINANCIAL', name='anomaly_type', create_type=False),
            nullable=False
        ),
        sa.Column('anomaly_code', sa.String(length=50), nullable=False),
        sa.Column(
            'severity',
            postgresql.ENUM('LOW', 'MEDIUM', 'HIGH', 'CRITICAL', name='anomaly_severity', create_type=False),
            nullable=False
        ),
        sa.Column('description', sa.String(length=500), nullable=False),
        sa.Column('detected_value', sa.JSON(), nullable=True),
        sa.Column('detection_metadata', sa.JSON(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['client_file_id'], ['client_files.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_anomaly_flags_anomaly_code'), 'anomaly_flags', ['anomaly_code'], unique=False)
    op.create_index(op.f('ix_anomaly_flags_anomaly_type'), 'anomaly_flags', ['anomaly_type'], unique=False)
    op.create_index(op.f('ix_anomaly_flags_client_file_id'), 'anomaly_flags', ['client_file_id'], unique=False)
    op.create_index('ix_anomaly_flags_file_severity', 'anomaly_flags', ['client_file_id', 'severity'], unique=False)
    op.create_index(op.f('ix_anomaly_flags_id'), 'anomaly_flags', ['id'], unique=False)
    op.create_index(op.f('ix_anomaly_flags_severity'), 'anomaly_flags', ['severity'], unique=False)

    # ============================================================
    # Étape 3 : Table ml_predictions
    # ============================================================
    op.create_table(
        'ml_predictions',
        sa.Column('client_file_id', sa.Integer(), nullable=False),
        sa.Column(
            'model_type',
            postgresql.ENUM('SCORING', 'ANOMALY', 'RULE_LEARNING', 'BANK_MATCHING', name='ml_model_type', create_type=False),
            nullable=False
        ),
        sa.Column('model_version', sa.String(length=50), nullable=False),
        sa.Column('score', sa.Float(), nullable=True),
        sa.Column(
            'category',
            postgresql.ENUM('A', 'B', 'C', 'D', name='scoring_category', create_type=False),
            nullable=True
        ),
        sa.Column('predicted_label', sa.String(length=50), nullable=True),
        sa.Column('confidence', sa.Float(), nullable=True),
        sa.Column('shap_values', sa.JSON(), nullable=True),
        sa.Column('prediction_metadata', sa.JSON(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['client_file_id'], ['client_files.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ml_predictions_client_file_id'), 'ml_predictions', ['client_file_id'], unique=False)
    op.create_index('ix_ml_predictions_file_type', 'ml_predictions', ['client_file_id', 'model_type'], unique=False)
    op.create_index(op.f('ix_ml_predictions_id'), 'ml_predictions', ['id'], unique=False)
    op.create_index(op.f('ix_ml_predictions_model_type'), 'ml_predictions', ['model_type'], unique=False)
    op.create_index(op.f('ix_ml_predictions_model_version'), 'ml_predictions', ['model_version'], unique=False)


def downgrade() -> None:
    # ============================================================
    # Étape 1 : Supprimer ml_predictions
    # ============================================================
    op.drop_index(op.f('ix_ml_predictions_model_version'), table_name='ml_predictions')
    op.drop_index(op.f('ix_ml_predictions_model_type'), table_name='ml_predictions')
    op.drop_index(op.f('ix_ml_predictions_id'), table_name='ml_predictions')
    op.drop_index('ix_ml_predictions_file_type', table_name='ml_predictions')
    op.drop_index(op.f('ix_ml_predictions_client_file_id'), table_name='ml_predictions')
    op.drop_table('ml_predictions')

    # ============================================================
    # Étape 2 : Supprimer anomaly_flags
    # ============================================================
    op.drop_index(op.f('ix_anomaly_flags_severity'), table_name='anomaly_flags')
    op.drop_index(op.f('ix_anomaly_flags_id'), table_name='anomaly_flags')
    op.drop_index('ix_anomaly_flags_file_severity', table_name='anomaly_flags')
    op.drop_index(op.f('ix_anomaly_flags_client_file_id'), table_name='anomaly_flags')
    op.drop_index(op.f('ix_anomaly_flags_anomaly_type'), table_name='anomaly_flags')
    op.drop_index(op.f('ix_anomaly_flags_anomaly_code'), table_name='anomaly_flags')
    op.drop_table('anomaly_flags')

    # ============================================================
    # Étape 3 : Supprimer les types ENUM
    # ============================================================
    op.execute("DROP TYPE IF EXISTS scoring_category;")
    op.execute("DROP TYPE IF EXISTS ml_model_type;")
    op.execute("DROP TYPE IF EXISTS anomaly_severity;")
    op.execute("DROP TYPE IF EXISTS anomaly_type;")