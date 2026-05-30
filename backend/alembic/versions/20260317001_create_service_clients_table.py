"""create service clients table

Revision ID: 20260317001
Revises: 20260310002
Create Date: 2026-03-17 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "20260317001"
down_revision: Union[str, None] = "20260310002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "service_clients",
        sa.Column("client_id", sa.String(length=120), nullable=False),
        sa.Column("client_secret_hash", sa.String(length=255), nullable=False),
        sa.Column("scopes", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_service_clients_client_id"), "service_clients", ["client_id"], unique=True)
    op.create_index(op.f("ix_service_clients_id"), "service_clients", ["id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_service_clients_id"), table_name="service_clients")
    op.drop_index(op.f("ix_service_clients_client_id"), table_name="service_clients")
    op.drop_table("service_clients")
