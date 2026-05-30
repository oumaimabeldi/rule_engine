"""Rename French column names to English

Revision ID: 20260305001
Revises: ed048898a188
Create Date: 2026-03-05 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20260305001'
down_revision: Union[str, None] = 'ed048898a188'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Rename columns in rules table
    op.alter_column('rules', 'nom', new_column_name='name')
    op.alter_column('rules', 'categorie', new_column_name='category')
    op.alter_column('rules', 'priorite', new_column_name='priority')
    op.alter_column('rules', 'statut', new_column_name='status')
    op.alter_column('rules', 'cree_par_id', new_column_name='created_by_id')
    
    # Update foreign key constraint name
    op.drop_constraint('rules_cree_par_id_fkey', 'rules', type_='foreignkey')
    op.create_foreign_key('rules_created_by_id_fkey', 'rules', 'users', ['created_by_id'], ['id'])


def downgrade() -> None:
    # Rename columns back to French
    op.drop_constraint('rules_created_by_id_fkey', 'rules', type_='foreignkey')
    op.create_foreign_key('rules_cree_par_id_fkey', 'rules', 'users', ['cree_par_id'], ['id'])
    
    op.alter_column('rules', 'name', new_column_name='nom')
    op.alter_column('rules', 'category', new_column_name='categorie')
    op.alter_column('rules', 'priority', new_column_name='priorite')
    op.alter_column('rules', 'status', new_column_name='statut')
    op.alter_column('rules', 'created_by_id', new_column_name='cree_par_id')
