"""Add password reset token hash and expiry to users.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "userindb",
        sa.Column(
            "reset_token_hash", sqlmodel.sql.sqltypes.AutoString(), nullable=True
        ),
    )
    op.add_column(
        "userindb", sa.Column("reset_token_expires", sa.DateTime(), nullable=True)
    )
    op.create_index(
        op.f("ix_userindb_reset_token_hash"),
        "userindb",
        ["reset_token_hash"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_userindb_reset_token_hash"), table_name="userindb")
    op.drop_column("userindb", "reset_token_expires")
    op.drop_column("userindb", "reset_token_hash")
