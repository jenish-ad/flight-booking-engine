"""Initial schema: users and orders.

Before Alembic, tables were made by SQLModel.metadata.create_all at startup.
This revision creates only the tables that are missing, so a database made
that way upgrades without needing `alembic stamp`.

Revision ID: 0001
Revises:
Create Date: 2026-12-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    existing = sa.inspect(op.get_bind()).get_table_names()

    if "userindb" not in existing:
        op.create_table(
            "userindb",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("email", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
            sa.Column("password", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_userindb_email", "userindb", ["email"], unique=True)

    if "orders" not in existing:
        op.create_table(
            "orders",
            sa.Column("id", sa.Uuid(), nullable=False),
            sa.Column("user_id", sa.Uuid(), nullable=False),
            sa.Column(
                "duffel_order_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False
            ),
            sa.Column(
                "booking_reference", sqlmodel.sql.sqltypes.AutoString(), nullable=False
            ),
            sa.Column(
                "total_amount", sa.Numeric(precision=12, scale=3), nullable=False
            ),
            sa.Column(
                "total_currency",
                sqlmodel.sql.sqltypes.AutoString(length=3),
                nullable=False,
            ),
            sa.Column("status", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
            sa.Column(
                "pending_cancellation_id",
                sqlmodel.sql.sqltypes.AutoString(),
                nullable=True,
            ),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("cancelled_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["user_id"], ["userindb.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_orders_user_id", "orders", ["user_id"])
        op.create_index(
            "ix_orders_duffel_order_id", "orders", ["duffel_order_id"], unique=True
        )


def downgrade() -> None:
    op.drop_table("orders")
    op.drop_table("userindb")
