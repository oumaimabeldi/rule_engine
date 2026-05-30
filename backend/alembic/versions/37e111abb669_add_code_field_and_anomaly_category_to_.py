"""add code field and ANOMALY category to rules

Revision ID: 37e111abb669
Revises: fb92ddc7dbda
Create Date: 2026-05-04 22:36:47.038714

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '37e111abb669'
down_revision: Union[str, None] = 'fb92ddc7dbda'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ============================================================
    # Étape 1 : Ajouter la valeur 'Anomaly' à l'enum rulecategory
    # ============================================================
    # Alembic ne détecte PAS automatiquement l'ajout de valeurs aux enums.
    # On le fait manuellement avec ALTER TYPE.
    # IF NOT EXISTS rend l'opération idempotente (rejouable sans erreur).
    op.execute("ALTER TYPE rulecategory ADD VALUE IF NOT EXISTS 'Anomaly';")

    # COMMIT explicite obligatoire avant d'utiliser la nouvelle valeur enum
    # dans la même transaction (limitation PostgreSQL).
    op.execute("COMMIT;")

    # ============================================================
    # Étape 2 : Ajouter la colonne 'code' à la table 'rules'
    # ============================================================
    op.add_column('rules', sa.Column('code', sa.String(length=50), nullable=True))
    op.create_index(op.f('ix_rules_code'), 'rules', ['code'], unique=True)


def downgrade() -> None:
    # ============================================================
    # Étape 1 : Supprimer l'index et la colonne 'code'
    # ============================================================
    op.drop_index(op.f('ix_rules_code'), table_name='rules')
    op.drop_column('rules', 'code')

    # ============================================================
    # Étape 2 : Note sur la suppression de la valeur enum 'Anomaly'
    # ============================================================
    # PostgreSQL ne permet PAS de supprimer une valeur d'un enum existant.
    # Pour le faire, il faudrait : créer un nouvel enum sans 'Anomaly',
    # convertir la colonne, supprimer l'ancien enum.
    # On laisse 'Anomaly' dans l'enum (sans danger si non utilisé).
    pass