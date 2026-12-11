"""vendors: an "Other" section (B109, PD-027)

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-11 12:00:00.000000

One change: drop the check ck_couple_vendor_section on couple_vendors.section. From
here on the API alone checks a vendor's section against VENDOR_SECTIONS, as it does
for checklist categories, so adding Other (or any later section) needs no database
change. Nothing is added in its place, no row changes and there's no data step.

Publish lists this as one `DROP CONSTRAINT ck_couple_vendor_section`; replit.md names
it for this release. If Publish already dropped it, the drop is skipped (B60).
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

# The sections 0007's check allowed, which a downgrade puts back.
BEFORE = ("venue", "food_drink", "flowers_decoration", "photo_video", "entertainment",
          "hair_makeup", "transportation")


def upgrade() -> None:
    safe.drop_constraint('ck_couple_vendor_section', 'couple_vendors', type_='check')


def downgrade() -> None:
    # Putting the old check back would fail on, or tempt someone to delete, vendors in
    # a section it doesn't allow (Other), so stop instead while any are there.
    allowed = ", ".join(f"'{s}'" for s in BEFORE)
    outside = op.get_bind().execute(sa.text(
        f"SELECT COUNT(*) FROM couple_vendors WHERE section NOT IN ({allowed})")).scalar()
    if outside:
        raise RuntimeError(
            f"{outside} vendor(s) are in the Other section (or another section the old "
            "check doesn't allow). Downgrading would have to move or delete them; that's "
            "the couple's call, so this stops. Ask the team.")
    safe.create_check_constraint('ck_couple_vendor_section', 'couple_vendors',
                                 f"section IN ({allowed})")
