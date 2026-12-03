"""Use integer for offer disk size and amount

Revision ID: 09c4f98718d4
Revises: 9b7a4d5f4c2e
Create Date: 2026-12-03 17:55:04.906496

"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "09c4f98718d4"
down_revision = "9b7a4d5f4c2e"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        "offer_disk",
        "size",
        existing_type=sa.SMALLINT(),
        type_=sa.Integer(),
        existing_nullable=False,
    )
    op.alter_column(
        "offer_disk",
        "amount",
        existing_type=sa.SMALLINT(),
        type_=sa.Integer(),
        existing_nullable=False,
    )


def downgrade():
    op.alter_column(
        "offer_disk",
        "amount",
        existing_type=sa.Integer(),
        type_=sa.SMALLINT(),
        existing_nullable=False,
    )
    op.alter_column(
        "offer_disk",
        "size",
        existing_type=sa.Integer(),
        type_=sa.SMALLINT(),
        existing_nullable=False,
    )
