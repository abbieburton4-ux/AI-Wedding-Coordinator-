"""vendors: an "Other" section (B109, PD-027)

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-11 12:00:00.000000

One change: the check on couple_vendors.section also allows 'other'. Every value it
allowed before is still allowed, so no existing vendor changes and nothing is moved or
deleted. There's no data step.

A check's condition can't be edited in place, so this drops ck_couple_vendor_section and
adds it back under the same name with the wider list. Doing that again is harmless, so
the migration also succeeds when Publish already made the change (B60).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from migrations import safe_ops as safe


# revision identifiers, used by Alembic.
revision: str = '0016'
down_revision: Union[str, None] = '0015'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

BEFORE = ("venue", "food_drink", "flowers_decoration", "photo_video", "entertainment",
          "hair_makeup", "transportation")
AFTER = BEFORE + ("other",)


def _condition(sections) -> str:
    return "section IN (" + ", ".join(f"'{s}'" for s in sections) + ")"


def upgrade() -> None:
    safe.replace_check_constraint('ck_couple_vendor_section', 'couple_vendors',
                                  _condition(AFTER))


def downgrade() -> None:
    # Narrowing the check would fail on, or tempt someone to delete, vendors the couple
    # put in Other, so stop instead while any are there.
    in_other = op.get_bind().execute(
        sa.text("SELECT COUNT(*) FROM couple_vendors WHERE section = 'other'")).scalar()
    if in_other:
        raise RuntimeError(
            f"{in_other} vendor(s) are in the Other section. Downgrading would have to "
            "move or delete them; that's the couple's call, so this stops. Ask the team.")
    safe.replace_check_constraint('ck_couple_vendor_section', 'couple_vendors',
                                  _condition(BEFORE))
