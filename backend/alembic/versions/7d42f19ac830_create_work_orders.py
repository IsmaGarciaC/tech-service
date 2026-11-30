"""create work orders

Revision ID: 7d42f19ac830
Revises: 2c997572e58f
Create Date: 2026-11-30

"""

import sqlalchemy as sa

from alembic import op

revision: str = "7d42f19ac830"
down_revision: str = "2c997572e58f"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "work_orders",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("device_id", sa.BigInteger(), nullable=False),
        sa.Column("problem_description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("technician_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "problem_description ~ '[^[:space:]]'",
            name="ck_work_orders_problem_description_not_blank",
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'in_progress', 'ready', 'delivered')",
            name="ck_work_orders_status",
        ),
        sa.CheckConstraint(
            "(status = 'delivered' AND delivered_at IS NOT NULL) OR "
            "(status <> 'delivered' AND delivered_at IS NULL)",
            name="ck_work_orders_delivery_timestamp",
        ),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_work_orders_device_id", "work_orders", ["device_id"])


def downgrade() -> None:
    op.drop_index("ix_work_orders_device_id", table_name="work_orders")
    op.drop_table("work_orders")
