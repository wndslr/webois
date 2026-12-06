"""add tags

Revision ID: a1b2c3d4e5f6
Revises: c9b2edd051a6
Create Date: 2026-12-02 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = 'c9b2edd051a6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'tags',
        sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('tags_pkey')),
        sa.UniqueConstraint('name', name=op.f('tags_name_key')),
    )
    op.create_table(
        'event_tags',
        sa.Column('event_id', sa.BigInteger(), nullable=False),
        sa.Column('tag_id', sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ['event_id'], ['events.id'], name=op.f('event_tags_event_id_fkey'), ondelete='CASCADE'
        ),
        sa.ForeignKeyConstraint(
            ['tag_id'], ['tags.id'], name=op.f('event_tags_tag_id_fkey'), ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('event_id', 'tag_id', name=op.f('event_tags_pkey')),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('event_tags')
    op.drop_table('tags')
