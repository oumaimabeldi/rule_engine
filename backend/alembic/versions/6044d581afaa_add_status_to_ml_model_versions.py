"""add_status_to_ml_model_versions

Revision ID: 6044d581afaa
Revises: 5b50f10a7a01
Create Date: 2026-05-15 13:13:47.148097

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '6044d581afaa'
down_revision: Union[str, None] = '5b50f10a7a01'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Creer l'ENUM model_version_status_enum ──────────
    status_enum = postgresql.ENUM(
        'PENDING', 'APPROVED', 'ARCHIVED', 'REJECTED',
        name='model_version_status_enum',
    )
    status_enum.create(op.get_bind(), checkfirst=True)

    # ── 2. Ajouter status avec server_default='APPROVED' ──
    # Les lignes existantes (XGBoost v1.0 deja en prod) sont
    # considerees APPROUVEES par defaut
    op.add_column(
        'ml_model_versions',
        sa.Column(
            'status',
            status_enum,
            nullable=False,
            server_default='APPROVED',
        ),
    )

    # ── 3. Approved_at et approved_by (nullable, pas besoin de default) ──
    op.add_column(
        'ml_model_versions',
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        'ml_model_versions',
        sa.Column('approved_by', sa.Integer(), nullable=True),
    )

    # ── 4. Index et FK ──
    op.create_index(
        op.f('ix_ml_model_versions_status'),
        'ml_model_versions', ['status'], unique=False,
    )
    op.create_foreign_key(
        'fk_ml_model_versions_approved_by',
        'ml_model_versions', 'users',
        ['approved_by'], ['id'], ondelete='SET NULL',
    )


def downgrade() -> None:
    op.drop_constraint(
        'fk_ml_model_versions_approved_by',
        'ml_model_versions', type_='foreignkey',
    )
    op.drop_index(
        op.f('ix_ml_model_versions_status'),
        table_name='ml_model_versions',
    )
    op.drop_column('ml_model_versions', 'approved_by')
    op.drop_column('ml_model_versions', 'approved_at')
    op.drop_column('ml_model_versions', 'status')

    # Supprimer l'ENUM
    sa.Enum(name='model_version_status_enum').drop(op.get_bind(), checkfirst=True)
