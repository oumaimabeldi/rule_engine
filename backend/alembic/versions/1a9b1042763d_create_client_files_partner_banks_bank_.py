"""create client_files, partner_banks, bank_evaluations tables

Revision ID: 1a9b1042763d
Revises: 20260317002
Create Date: 2026-05-02 22:02:13.105096

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '1a9b1042763d'
down_revision: Union[str, None] = '20260317002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ============================================================
    # Étape 1 : Créer les types ENUM (idempotent, anti-bug Alembic)
    # ============================================================
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'client_file_label') THEN
                CREATE TYPE client_file_label AS ENUM ('ACCEPTED', 'PENDING', 'REJECTED');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'client_file_source') THEN
                CREATE TYPE client_file_source AS ENUM ('SYNTHETIC', 'REAL');
            END IF;
        END
        $$;
    """)

    # ============================================================
    # Étape 2 : Table client_files
    # ============================================================
    op.create_table(
        'client_files',
        sa.Column('client_external_id', sa.String(length=50), nullable=True),
        sa.Column('data', sa.JSON(), nullable=False),
        sa.Column(
            'label',
            postgresql.ENUM('ACCEPTED', 'PENDING', 'REJECTED', name='client_file_label', create_type=False),
            nullable=False
        ),
        sa.Column('label_motif', sa.String(length=500), nullable=True),
        sa.Column(
            'source',
            postgresql.ENUM('SYNTHETIC', 'REAL', name='client_file_source', create_type=False),
            nullable=False
        ),
        sa.Column('processed', sa.Boolean(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_client_files_client_external_id'), 'client_files', ['client_external_id'], unique=False)
    op.create_index(op.f('ix_client_files_id'), 'client_files', ['id'], unique=False)
    op.create_index(op.f('ix_client_files_label'), 'client_files', ['label'], unique=False)
    op.create_index('ix_client_files_label_source', 'client_files', ['label', 'source'], unique=False)
    op.create_index(op.f('ix_client_files_source'), 'client_files', ['source'], unique=False)

    # ============================================================
    # Étape 3 : Table partner_banks
    # ============================================================
    op.create_table(
        'partner_banks',
        sa.Column('code', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('eligibility_rules', sa.JSON(), nullable=False),
        sa.Column('accepted_credit_types', sa.JSON(), nullable=False),
        sa.Column('min_amount', sa.Integer(), nullable=True),
        sa.Column('max_amount', sa.Integer(), nullable=True),
        sa.Column('min_duration_months', sa.Integer(), nullable=True),
        sa.Column('max_duration_months', sa.Integer(), nullable=True),
        sa.Column('priority_score', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_partner_banks_code'), 'partner_banks', ['code'], unique=True)
    op.create_index(op.f('ix_partner_banks_id'), 'partner_banks', ['id'], unique=False)

    # ============================================================
    # Étape 4 : Table bank_evaluations (avec FK vers les 2 précédentes)
    # ============================================================
    op.create_table(
        'bank_evaluations',
        sa.Column('client_file_id', sa.Integer(), nullable=False),
        sa.Column('bank_id', sa.Integer(), nullable=False),
        sa.Column('is_eligible', sa.Boolean(), nullable=False),
        sa.Column('compatibility_score', sa.Float(), nullable=True),
        sa.Column('failed_rules', sa.JSON(), nullable=True),
        sa.Column('evaluation_metadata', sa.JSON(), nullable=True),
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['bank_id'], ['partner_banks.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['client_file_id'], ['client_files.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bank_evaluations_bank_id'), 'bank_evaluations', ['bank_id'], unique=False)
    op.create_index(op.f('ix_bank_evaluations_client_file_id'), 'bank_evaluations', ['client_file_id'], unique=False)
    op.create_index('ix_bank_evaluations_file_eligible', 'bank_evaluations', ['client_file_id', 'is_eligible'], unique=False)
    op.create_index(op.f('ix_bank_evaluations_id'), 'bank_evaluations', ['id'], unique=False)
    op.create_index(op.f('ix_bank_evaluations_is_eligible'), 'bank_evaluations', ['is_eligible'], unique=False)


def downgrade() -> None:
    # ============================================================
    # Étape 1 : Supprimer bank_evaluations (a des FK vers les autres)
    # ============================================================
    op.drop_index(op.f('ix_bank_evaluations_is_eligible'), table_name='bank_evaluations')
    op.drop_index(op.f('ix_bank_evaluations_id'), table_name='bank_evaluations')
    op.drop_index('ix_bank_evaluations_file_eligible', table_name='bank_evaluations')
    op.drop_index(op.f('ix_bank_evaluations_client_file_id'), table_name='bank_evaluations')
    op.drop_index(op.f('ix_bank_evaluations_bank_id'), table_name='bank_evaluations')
    op.drop_table('bank_evaluations')

    # ============================================================
    # Étape 2 : Supprimer partner_banks
    # ============================================================
    op.drop_index(op.f('ix_partner_banks_id'), table_name='partner_banks')
    op.drop_index(op.f('ix_partner_banks_code'), table_name='partner_banks')
    op.drop_table('partner_banks')

    # ============================================================
    # Étape 3 : Supprimer client_files
    # ============================================================
    op.drop_index(op.f('ix_client_files_source'), table_name='client_files')
    op.drop_index('ix_client_files_label_source', table_name='client_files')
    op.drop_index(op.f('ix_client_files_label'), table_name='client_files')
    op.drop_index(op.f('ix_client_files_id'), table_name='client_files')
    op.drop_index(op.f('ix_client_files_client_external_id'), table_name='client_files')
    op.drop_table('client_files')

    # ============================================================
    # Étape 4 : Supprimer les types ENUM (sinon ils restent fantômes)
    # ============================================================
    op.execute("DROP TYPE IF EXISTS client_file_source;")
    op.execute("DROP TYPE IF EXISTS client_file_label;")