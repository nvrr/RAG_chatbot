"""added refund status and webhookEvent,added enums

Revision ID: fc3a6030cc11
Revises: 1d268100a7fc
Create Date: 2026-12-12 17:14:54.727779

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'fc3a6030cc11'
down_revision: Union[str, Sequence[str], None] = '1d268100a7fc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "webhook_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.String(length=100), nullable=False),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column(
            "is_processed",
            sa.Boolean(),
            server_default="false",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "event_type IN "
            "('payment.captured', 'payment.failed', "
            "'refund.processed', 'refund.failed')",
            name="ck_webhook_event_type",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id"),
    )

    op.add_column(
        "payment_attempts",
        sa.Column("gateway_refund_id", sa.String(100), nullable=True),
    )

    op.add_column(
        "payment_attempts",
        sa.Column("refund_status", sa.String(30), nullable=True),
    )

    op.create_unique_constraint(
        "uq_payment_attempts_gateway_refund_id",
        "payment_attempts",
        ["gateway_refund_id"],
    )

    op.create_check_constraint(
        "ck_payment_attempts_refund_status",
        "payment_attempts",
        "refund_status IS NULL OR refund_status IN "
        "('requested', 'pending', 'processed', 'failed')",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_payment_attempts_refund_status",
        "payment_attempts",
        type_="check",
    )

    op.drop_constraint(
        "uq_payment_attempts_gateway_refund_id",
        "payment_attempts",
        type_="unique",
    )

    op.drop_column("payment_attempts", "refund_status")
    op.drop_column("payment_attempts", "gateway_refund_id")

    op.drop_table("webhook_events")
