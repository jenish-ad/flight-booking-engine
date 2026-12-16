"""Make payments provider-neutral for Khalti: provider, provider_token, provider_ref.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Batch mode so SQLite, which can't rename or add constrained columns in
    # place, copies the table; PostgreSQL runs plain ALTERs.
    with op.batch_alter_table("payments") as batch:
        # Every payment before this revision was an eSewa payment.
        batch.add_column(
            sa.Column(
                "provider",
                sqlmodel.sql.sqltypes.AutoString(length=16),
                nullable=False,
                server_default="esewa",
            )
        )
        batch.add_column(
            sa.Column(
                "provider_token", sqlmodel.sql.sqltypes.AutoString(), nullable=True
            )
        )
        batch.alter_column("esewa_ref", new_column_name="provider_ref")
        batch.create_index(
            op.f("ix_payments_provider_token"), ["provider_token"], unique=True
        )
    # The model sets provider on every insert; the default was only for old rows.
    with op.batch_alter_table("payments") as batch:
        batch.alter_column("provider", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("payments") as batch:
        batch.drop_index(op.f("ix_payments_provider_token"))
        batch.alter_column("provider_ref", new_column_name="esewa_ref")
        batch.drop_column("provider_token")
        batch.drop_column("provider")
