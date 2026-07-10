"""Create markets table.

Revision ID: 202607100001
Revises:
Create Date: 2026-07-10 00:00:01 UTC
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "202607100001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the initial market snapshot table."""

    op.create_table(
        "markets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("polymarket_id", sa.String(length=64), nullable=False),
        sa.Column("question", sa.Text(), nullable=True),
        sa.Column("condition_id", sa.String(length=128), nullable=True),
        sa.Column("slug", sa.String(length=255), nullable=True),
        sa.Column("category", sa.String(length=128), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("outcomes", sa.JSON(), nullable=False),
        sa.Column("outcome_prices", sa.JSON(), nullable=False),
        sa.Column("volume", sa.Numeric(20, 8), nullable=True),
        sa.Column("volume_24h", sa.Numeric(20, 8), nullable=True),
        sa.Column("liquidity", sa.Numeric(20, 8), nullable=True),
        sa.Column("best_bid", sa.Numeric(20, 8), nullable=True),
        sa.Column("best_ask", sa.Numeric(20, 8), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=True),
        sa.Column("closed", sa.Boolean(), nullable=True),
        sa.Column("enable_order_book", sa.Boolean(), nullable=True),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_data", sa.JSON(), nullable=False),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_markets_polymarket_id",
        "markets",
        ["polymarket_id"],
        unique=True,
    )
    op.create_index("ix_markets_condition_id", "markets", ["condition_id"])
    op.create_index("ix_markets_slug", "markets", ["slug"])
    op.create_index("ix_markets_category", "markets", ["category"])


def downgrade() -> None:
    """Drop the initial market snapshot table."""

    op.drop_index("ix_markets_category", table_name="markets")
    op.drop_index("ix_markets_slug", table_name="markets")
    op.drop_index("ix_markets_condition_id", table_name="markets")
    op.drop_index("ix_markets_polymarket_id", table_name="markets")
    op.drop_table("markets")

