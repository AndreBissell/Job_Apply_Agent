"""add llm_usage.service_tier

Which tier served an LLM call: 'standard' or 'flex' (Gemini Flex PayGo, half price;
docs/flex-paygo-plan.md decision 6), from the response's ``traffic_type``. Nullable with
no default: old rows stay NULL, which reads as standard. A label, no FK, no index.

Revision ID: a5c2e8f1d407
Revises: e3a7c1d9f264
Create Date: 2026-12-09 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a5c2e8f1d407'
down_revision: Union[str, Sequence[str], None] = 'e3a7c1d9f264'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('llm_usage', sa.Column('service_tier', sa.Text(), nullable=True))


def downgrade() -> None:
    # batch mode: SQLite can't drop a column in place on older versions
    with op.batch_alter_table('llm_usage') as batch:
        batch.drop_column('service_tier')
