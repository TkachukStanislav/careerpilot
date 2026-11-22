"""add vacancy embedding

Revision ID: 5b1d2c3e4f60
Revises: ac94f64a2b6f
Create Date: 2026-11-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector


# revision identifiers, used by Alembic.
revision: str = "5b1d2c3e4f60"
down_revision: Union[str, Sequence[str], None] = "ac94f64a2b6f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column("vacancies", sa.Column("embedding", Vector(384), nullable=True))


def downgrade() -> None:
    op.drop_column("vacancies", "embedding")