from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import (
    Boolean, Column, JSON, String, Text, Date, Time, CheckConstraint, UniqueConstraint, false,
    text,
)
from typing import Optional, List, Dict, Any
import datetime
import uuid

# Predictable constraint names, so later migrations can alter or drop a constraint by
# name on both SQLite (batch mode) and Postgres. Set before any table is defined.
# There is deliberately no "ck" entry: a check-constraint convention would rename the
# existing named checks, so every CheckConstraint must be given an explicit name.
# "ix" matches SQLAlchemy's default, which the existing indexes already use.
# Never change this mapping once a real database exists: the existing migrations take
# their constraint names from it at run time, so a change would make fresh databases
# differ from deployed ones.
SQLModel.metadata.naming_convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

def generate_uuid_str() -> str:
    return str(uuid.uuid4())

def utcnow() -> datetime.datetime:
    """Naive UTC timestamp. Matches the naive DateTime columns and replaces the
    deprecated datetime.datetime.utcnow()."""
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

class User(SQLModel, table=True):
    __tablename__ = "users"
    
    id: str = Field(primary_key=True, description="Firebase authentication UID")
    role: str = Field(description="Always couple since PD-003 (planner/admin removed)")
    name: str
    email: str = Field(index=True)
    phone: Optional[str] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    weddings_owned: List["Wedding"] = Relationship(
        back_populates="couple_user",
        sa_relationship_kwargs={"foreign_keys": "[Wedding.couple_user_id]"}
    )
    weddings_managed: List["Wedding"] = Relationship(
        back_populates="planner_user",
        sa_relationship_kwargs={"foreign_keys": "[Wedding.planner_user_id]"}
    )


class Wedding(SQLModel, table=True):
    __tablename__ = "weddings"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    couple_user_id: str = Field(foreign_key="users.id")
    planner_user_id: Optional[str] = Field(default=None, foreign_key="users.id")
    venue_id: Optional[str] = Field(default=None, foreign_key="venues.id")
    
    wedding_date: Optional[datetime.date] = Field(default=None, sa_column=Column(Date))
    wedding_date_start: Optional[datetime.date] = Field(default=None, sa_column=Column(Date))
    wedding_date_end: Optional[datetime.date] = Field(default=None, sa_column=Column(Date))
    
    region: str
    ceremony_type: str
    guest_count_estimate: int
    # The intake estimate, a legacy float. Blank when the couple haven't decided their
    # budget yet (PD-009); never 0 as a stand-in.
    budget_total: Optional[float] = Field(default=None)
    # The couple's own total for the budget screen (PD-004), in whole US cents. Blank
    # until they set it; the setup form fills it in when they give a budget (PD-009).
    budget_total_cents: Optional[int] = Field(default=None)
    # The day wedding_date was last set or changed. Checklist stages already past on
    # that day form the "Catch up" group; stages that pass later show as overdue (PD-007).
    wedding_date_set_on: Optional[datetime.date] = Field(default=None, sa_column=Column(Date))
    # The couple's own "This date is confirmed" switch (B48). Only they turn it on; while
    # it's off the app calls the date and its due dates provisional. Changing the date
    # leaves it as it is.
    wedding_date_confirmed: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, server_default=false()),
    )
    # When the owner's checklist was imported (manage_checklist.py), so it runs once.
    checklist_imported_at: Optional[datetime.datetime] = Field(default=None)
    # The suggested budget categories the couple removed (B71), by their suggested
    # name, so the Budget screen stops offering them until the couple ask to see them
    # again. Blank means none.
    declined_budget_defaults: Optional[List[str]] = Field(
        default=None, sa_column=Column(JSON, nullable=True))
    currency: str = Field(default="EUR")
    style_notes: Optional[str] = Field(default=None, sa_column=Column(Text))
    status: str = Field(default="intake")  # intake, planning, booked, completed, cancelled
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    couple_user: User = Relationship(
        back_populates="weddings_owned",
        sa_relationship_kwargs={"foreign_keys": "[Wedding.couple_user_id]"}
    )
    planner_user: Optional[User] = Relationship(
        back_populates="weddings_managed",
        sa_relationship_kwargs={"foreign_keys": "[Wedding.planner_user_id]"}
    )
    venue: Optional["Venue"] = Relationship(back_populates="weddings")
    
    budget_lines: List["BudgetLine"] = Relationship(
        back_populates="wedding",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    timeline_items: List["TimelineItem"] = Relationship(
        back_populates="wedding",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    bookings: List["Booking"] = Relationship(
        back_populates="wedding",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    guests: List["Guest"] = Relationship(
        back_populates="wedding",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    payments: List["Payment"] = Relationship(
        back_populates="wedding",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    decision_logs: List["AgentDecisionLog"] = Relationship(
        back_populates="wedding",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class Venue(SQLModel, table=True):
    __tablename__ = "venues"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    name: str
    address: str
    region: str
    venue_type: str
    capacity_min: Optional[int] = None
    capacity_max: Optional[int] = None
    indoor_outdoor: int = Field(default=1)  # 1=both, 2=indoor-only, 3=outdoor-only (matches seed data)
    on_site_accommodation: int = Field(default=0)  # 0=No, 1=Yes (matches seed data)
    contact_info: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    pricing_summary: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    eircode: Optional[str] = None
    source: str = Field(default="manual")
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    weddings: List[Wedding] = Relationship(back_populates="venue")
    availabilities: List["VenueAvailability"] = Relationship(
        back_populates="venue",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    bookings: List["Booking"] = Relationship(back_populates="venue")


class Supplier(SQLModel, table=True):
    __tablename__ = "suppliers"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    name: str
    category: str
    location: str
    contact_info: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    pricing_summary: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    attributes: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    source: str = Field(default="manual")
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    availabilities: List["SupplierAvailability"] = Relationship(
        back_populates="supplier",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    bookings: List["Booking"] = Relationship(back_populates="supplier")


class VenueAvailability(SQLModel, table=True):
    __tablename__ = "venue_availabilities"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    venue_id: str = Field(foreign_key="venues.id")
    date: datetime.date = Field(sa_column=Column(Date))
    start_time: Optional[datetime.time] = Field(default=None, sa_column=Column(Time))
    end_time: Optional[datetime.time] = Field(default=None, sa_column=Column(Time))
    source: str = Field(default="manual")
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    venue: Venue = Relationship(back_populates="availabilities")


class SupplierAvailability(SQLModel, table=True):
    __tablename__ = "supplier_availabilities"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    supplier_id: str = Field(foreign_key="suppliers.id")
    date: datetime.date = Field(sa_column=Column(Date))
    start_time: Optional[datetime.time] = Field(default=None, sa_column=Column(Time))
    end_time: Optional[datetime.time] = Field(default=None, sa_column=Column(Time))
    source: str = Field(default="manual")
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    supplier: Supplier = Relationship(back_populates="availabilities")


class Booking(SQLModel, table=True):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint(
            "(venue_id IS NULL) <> (supplier_id IS NULL)",
            name="chk_booking_polymorphic"
        ),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id")
    venue_id: Optional[str] = Field(default=None, foreign_key="venues.id")
    supplier_id: Optional[str] = Field(default=None, foreign_key="suppliers.id")
    status: str = Field(default="shortlisted")  # shortlisted, inquired, quoted, booked, declined, cancelled
    sourced_by_agent_id: Optional[str] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    wedding: Wedding = Relationship(back_populates="bookings")
    venue: Optional[Venue] = Relationship(back_populates="bookings")
    supplier: Optional[Supplier] = Relationship(back_populates="bookings")
    
    quotes: List["Quote"] = Relationship(
        back_populates="booking",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    contract: Optional["Contract"] = Relationship(
        back_populates="booking",
        sa_relationship_kwargs={"cascade": "all, delete-orphan", "uselist": False}
    )
    payments: List["SupplierPayment"] = Relationship(
        back_populates="booking",
        sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )
    decision_logs: List["AgentDecisionLog"] = Relationship(back_populates="booking")


class Quote(SQLModel, table=True):
    __tablename__ = "quotes"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    booking_id: str = Field(foreign_key="bookings.id")
    line_items: List[Dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    total_amount: float
    currency: str = Field(default="EUR")
    status: str = Field(default="pending")  # pending, accepted, declined, expired
    generated_by_agent_id: Optional[str] = None
    rationale_text: Optional[str] = Field(default=None, sa_column=Column(Text))
    expires_at: Optional[datetime.datetime] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    booking: Booking = Relationship(back_populates="quotes")


class Contract(SQLModel, table=True):
    __tablename__ = "contracts"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    booking_id: str = Field(foreign_key="bookings.id")
    contract_pdf_url: str
    signed_by: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    terms_snapshot: Optional[str] = Field(default=None, sa_column=Column(Text))
    risk_flags: List[Dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    reviewed_by_agent_id: Optional[str] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    booking: Booking = Relationship(back_populates="contract")


class Payment(SQLModel, table=True):
    __tablename__ = "payments"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    payer_user_id: str = Field(foreign_key="users.id")
    wedding_id: str = Field(foreign_key="weddings.id")
    amount: float
    currency: str = Field(default="EUR")
    stripe_payment_id: str
    status: str
    payment_type: str = Field(default="coordinator_fee")  # coordinator_fee, planner_setup
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    wedding: Wedding = Relationship(back_populates="payments")


class Subscription(SQLModel, table=True):
    __tablename__ = "subscriptions"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    user_id: str = Field(foreign_key="users.id")
    plan: str
    amount: float
    currency: str = Field(default="EUR")
    stripe_subscription_id: str
    status: str
    started_at: datetime.datetime
    created_at: datetime.datetime = Field(default_factory=utcnow)


class SupplierPayment(SQLModel, table=True):
    __tablename__ = "supplier_payments"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    booking_id: str = Field(foreign_key="bookings.id")
    amount: float
    currency: str = Field(default="EUR")
    kind: str  # deposit, balance, additional
    external_reference: Optional[str] = None
    paid_on: datetime.date = Field(sa_column=Column(Date))
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    booking: Booking = Relationship(back_populates="payments")


class BudgetLine(SQLModel, table=True):
    __tablename__ = "budget_lines"

    id: str = Field(primary_key=True, description="Prefix: bl_")
    wedding_id: str = Field(foreign_key="weddings.id")
    category: str
    allocated_amount: float
    spent_amount: float = Field(default=0.0)
    created_at: datetime.datetime = Field(default_factory=utcnow)
    updated_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    wedding: Wedding = Relationship(back_populates="budget_lines")


class TimelineItem(SQLModel, table=True):
    __tablename__ = "timeline_items"

    id: str = Field(primary_key=True, description="Prefix: ti_")
    wedding_id: str = Field(foreign_key="weddings.id")
    kind: str  # planning, day_of
    title: str
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    due_at: datetime.date = Field(sa_column=Column(Date))
    status: str = Field(default="todo")  # todo, in_progress, done
    generated_by_agent_id: Optional[str] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    wedding: Wedding = Relationship(back_populates="timeline_items")


class Guest(SQLModel, table=True):
    __tablename__ = "guests"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id")
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    rsvp_status: str = Field(default="invited")  # invited, attending, declined
    dietary: Optional[str] = Field(default=None, sa_column=Column(Text))
    plus_one: bool = Field(default=False)
    table_number: Optional[int] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)

    # Relationships
    wedding: Wedding = Relationship(back_populates="guests")


class AgentDecisionLog(SQLModel, table=True):
    __tablename__ = "agent_decision_logs"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    agent_id: str
    model_id: Optional[str] = None
    prompt_version: Optional[str] = None
    wedding_id: str = Field(foreign_key="weddings.id")
    user_id: Optional[str] = Field(default=None, foreign_key="users.id")
    booking_id: Optional[str] = Field(default=None, foreign_key="bookings.id")
    parent_decision_id: Optional[str] = Field(default=None, foreign_key="agent_decision_logs.id")
    trigger: str
    timestamp: datetime.datetime = Field(default_factory=utcnow)
    decision_type: str
    status: str  # success, error, blocked_by_guardrail, overridden
    error_kind: Optional[str] = None
    error_message: Optional[str] = Field(default=None, sa_column=Column(Text))
    rationale_summary: Optional[str] = Field(default=None, sa_column=Column(Text))
    input_payload: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    output_payload: Dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    confidence_score: Optional[float] = None
    latency_ms: Optional[int] = None
    tokens_input: Optional[int] = None
    tokens_output: Optional[int] = None
    external_api_calls: List[Dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    follow_up_actions: List[Dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    overridden_by_user_id: Optional[str] = None

    # Relationships
    wedding: Wedding = Relationship(back_populates="decision_logs")
    booking: Optional[Booking] = Relationship(back_populates="decision_logs")
    parent_decision: Optional["AgentDecisionLog"] = Relationship(
        sa_relationship_kwargs={"remote_side": "AgentDecisionLog.id"}
    )


# --- Budget (PD-004). Every amount is whole US cents; nothing here is a float. ---

PAYMENT_KINDS = ("deposit", "payment")


class BudgetCategory(SQLModel, table=True):
    """A budget category the couple named, with what they plan to spend on it."""
    __tablename__ = "budget_categories"
    __table_args__ = (
        CheckConstraint(
            "planned_cents IS NULL OR planned_cents >= 0", name="ck_budget_category_planned"
        ),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    name: str
    planned_cents: Optional[int] = None
    # Where the couple put it on the Budget screen, lowest first (B67). The app numbers
    # every category it adds; one without a number (added outside the app) goes last,
    # in the order added.
    sort_order: Optional[int] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)
    updated_at: datetime.datetime = Field(default_factory=utcnow)


class BudgetCost(SQLModel, table=True):
    """An expense under a category: who it's with, what it costs, and its contract.

    The cost the budget counts is final (shown as "Actual cost", PD-016), else quoted,
    else estimated (see
    ``utils/budget_math.py``). Only the couple change ``contract_status``; no agent
    does (rule 4). Archived expenses are kept but left out of every total.
    """
    __tablename__ = "budget_costs"
    __table_args__ = (
        CheckConstraint(
            "quoted_cents IS NULL OR quoted_cents >= 0", name="ck_budget_cost_quoted"
        ),
        CheckConstraint(
            "estimated_cents IS NULL OR estimated_cents >= 0", name="ck_budget_cost_estimated"
        ),
        CheckConstraint(
            "final_cents IS NULL OR final_cents >= 0", name="ck_budget_cost_final"
        ),
        CheckConstraint(
            "contract_status IN ('none', 'sent', 'signed')", name="ck_budget_cost_contract"
        ),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    category_id: str = Field(foreign_key="budget_categories.id", index=True, ondelete="CASCADE")
    vendor_name: str = Field(description="Free text typed by the couple")
    quoted_cents: Optional[int] = None
    estimated_cents: Optional[int] = None
    final_cents: Optional[int] = None
    contract_status: str = Field(
        default="none",
        sa_column=Column(String, nullable=False, server_default=text("'none'")),
    )
    payment_method: Optional[str] = None
    notes: Optional[str] = Field(default=None, sa_column=Column(Text))
    # A link the couple paste, such as the contract in their Google Drive (PD-013 a).
    link_url: Optional[str] = None
    # The vendor on the Vendors page this expense is with, if the couple linked one.
    couple_vendor_id: Optional[str] = Field(
        default=None, foreign_key="couple_vendors.id", index=True, ondelete="SET NULL"
    )
    archived: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, server_default=false()),
    )
    # A tip (PD-017) is an expense linked to the one it's for, in the same category.
    # The link is cleared when the couple keep it as a plain line after removing or
    # archiving that expense, and then it's no longer a tip.
    tip_for_cost_id: Optional[str] = Field(
        default=None, foreign_key="budget_costs.id", index=True, ondelete="SET NULL"
    )
    # A percentage tip, in hundredths of a percent (2000 is 20%); None for a tip typed
    # in dollars, whose amount is final_cents. A percentage tip's amount is worked out
    # on read from the linked expense's cost; final_cents holds it only once a payment
    # on the tip is ticked paid, so a paid figure never moves by itself.
    tip_basis_points: Optional[int] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)
    updated_at: datetime.datetime = Field(default_factory=utcnow)


class BudgetPayer(SQLModel, table=True):
    """Someone who pays for things, from the couple's "People who pay" list (PD-016).

    The couple type the names in the app, so real names live only in the database,
    never in code (rule 3). Choosing a payer on a payment never marks it paid.
    """
    __tablename__ = "budget_payers"

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    name: str
    created_at: datetime.datetime = Field(default_factory=utcnow)


class BudgetPayment(SQLModel, table=True):
    """A deposit or later payment on a vendor cost.

    ``paid`` changes only when a signed-in owner or editor ticks it (hard rule 4);
    no agent or background job writes it.
    """
    __tablename__ = "budget_payments"
    __table_args__ = (
        CheckConstraint("amount_cents > 0", name="ck_budget_payment_amount"),
        CheckConstraint("kind IN ('deposit', 'payment')", name="ck_budget_payment_kind"),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    cost_id: str = Field(foreign_key="budget_costs.id", index=True, ondelete="CASCADE")
    kind: str = Field(default="payment", description="deposit or payment")
    # The couple's own name for it, such as "Second installment" (PD-025); shown in
    # place of "Deposit"/"Payment". Blank until they type one.
    title: Optional[str] = None
    amount_cents: int
    due_on: Optional[datetime.date] = Field(default=None, sa_column=Column(Date))
    paid: bool = Field(default=False)
    paid_at: Optional[datetime.datetime] = None
    paid_by_user_id: Optional[str] = Field(
        default=None, foreign_key="users.id", ondelete="SET NULL"
    )
    # The day the couple say they paid, which may differ from when they ticked it
    # (paid_at). Set only on a paid payment, and cleared when it's unticked.
    paid_on: Optional[datetime.date] = Field(default=None, sa_column=Column(Date))
    method: Optional[str] = None
    reference: Optional[str] = None
    notes: Optional[str] = Field(default=None, sa_column=Column(Text))
    link_url: Optional[str] = None
    # A refundable security deposit: tracked, but not part of the expense's cost.
    refundable: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, server_default=false()),
    )
    # Who paid or will pay it (PD-016), from the "People who pay" list; blank until
    # the couple say. Not ``paid_by_user_id``, which is who ticked it in the app.
    payer_id: Optional[str] = Field(
        default=None, foreign_key="budget_payers.id", index=True, ondelete="SET NULL"
    )
    created_at: datetime.datetime = Field(default_factory=utcnow)


class BudgetContribution(SQLModel, table=True):
    """Who is contributing what, optionally towards one category.

    ``contributor`` is a free-text role label such as "Groom's parents".
    """
    __tablename__ = "budget_contributions"
    __table_args__ = (
        CheckConstraint("amount_cents >= 0", name="ck_budget_contribution_amount"),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    contributor: str
    amount_cents: int
    category_id: Optional[str] = Field(
        default=None, foreign_key="budget_categories.id", index=True, ondelete="SET NULL"
    )
    created_at: datetime.datetime = Field(default_factory=utcnow)


ACCESS_LEVELS = ("viewer", "editor", "owner")  # lowest to highest


class WeddingMember(SQLModel, table=True):
    """Who may open a wedding, and at what level (PD-002).

    Rows are keyed by email so the owner can add someone before they first sign in;
    ``user_id`` is filled in when that person signs in with a verified email.
    """
    __tablename__ = "wedding_members"
    __table_args__ = (
        UniqueConstraint("wedding_id", "email", name="uq_wedding_member_email"),
        CheckConstraint("level IN ('viewer', 'editor', 'owner')", name="ck_wedding_member_level"),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    email: str = Field(index=True, description="Stored trimmed and lower-case")
    level: str = Field(description="viewer, editor or owner")
    user_id: Optional[str] = Field(
        default=None, foreign_key="users.id", index=True, ondelete="SET NULL"
    )
    created_at: datetime.datetime = Field(default_factory=utcnow)


# --- Planning checklist (PD-007). One shared list per wedding. ---

CHECKLIST_SOURCES = ("owner_list", "tradition", "ai_timeline", "couple")


class ChecklistTask(SQLModel, table=True):
    """One task on the wedding's planning checklist.

    ``stage`` is a key from ``app.utils.checklist.STAGES``; due dates aren't stored,
    they're worked out from the wedding date. ``source_ref`` identifies where an
    imported task came from (an item id in the owner's list, a tradition id, a
    Wildman BT payment task V1-V3, a Chicago task C1-C12, or the old timeline row),
    so an import can't add the same task twice. Ticking a task never touches a
    payment or booking (rule 4).
    """
    __tablename__ = "checklist_tasks"
    __table_args__ = (
        UniqueConstraint("wedding_id", "source_ref", name="uq_checklist_task_source_ref"),
        CheckConstraint(
            "source IN ('owner_list', 'tradition', 'ai_timeline', 'couple')",
            name="ck_checklist_task_source",
        ),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    stage: str
    title: str
    position: int = Field(default=0)
    done: bool = Field(default=False)
    done_at: Optional[datetime.datetime] = None
    done_by_user_id: Optional[str] = Field(
        default=None, foreign_key="users.id", ondelete="SET NULL"
    )
    notes: Optional[str] = Field(default=None, sa_column=Column(Text))
    source: str = Field(default="couple")
    source_ref: Optional[str] = None
    # A key from ``app.utils.checklist.CATEGORIES``; NULL shows as "Other" (PD-021).
    # Checked by the API rather than a database check, so a later category needs no
    # constraint change on publish.
    category: Optional[str] = None
    created_at: datetime.datetime = Field(default_factory=utcnow)
    updated_at: datetime.datetime = Field(default_factory=utcnow)


# --- The couple's own vendors (PD-012, B62). ---

# The Vendors screen's sections, in the order it shows them. "other" (PD-027) is for a
# vendor that fits none of the rest, so it comes last.
VENDOR_SECTIONS = (
    "venue", "food_drink", "flowers_decoration", "photo_video", "entertainment",
    "hair_makeup", "transportation", "other",
)
# Sections a wedding may well leave empty: while empty, they aren't "still to do".
OPTIONAL_VENDOR_SECTIONS = ("other",)
# Set only by the couple; no agent ever changes it (rule 4).
VENDOR_STATUSES = ("looking", "contacted", "booked")
# The fourth status the couple see, "Not selected" (PD-012 follow-up 2), is the
# `not_selected` flag rather than a fourth `status` value: adding a column is all
# Publish has to do, where widening the check constraint would mean a DROP (B60).
NOT_SELECTED = "not_selected"


class CoupleVendor(SQLModel, table=True):
    """A vendor the couple added to one of their Vendors sections.

    Contact fields are the vendor's business details. They're shown to the wedding
    party but never sent to the AI or written to the decision log.
    """
    __tablename__ = "couple_vendors"
    __table_args__ = (
        CheckConstraint(
            "section IN ('venue', 'food_drink', 'flowers_decoration', 'photo_video', "
            "'entertainment', 'hair_makeup', 'transportation', 'other')",
            name="ck_couple_vendor_section",
        ),
        CheckConstraint(
            "status IN ('looking', 'contacted', 'booked')", name="ck_couple_vendor_status"
        ),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    wedding_id: str = Field(foreign_key="weddings.id", index=True, ondelete="CASCADE")
    section: str
    name: str
    website: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: str = Field(default="looking")
    # The couple ruled this vendor out. While it's on, `status` keeps whatever it was
    # (it may say "booked"), so always read the status through `shown_status`, never
    # `status` alone. Choosing another status turns it off. Only the couple set it
    # (rule 4).
    not_selected: bool = Field(
        default=False,
        sa_column=Column(Boolean, nullable=False, server_default=false()),
    )
    notes: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime.datetime = Field(default_factory=utcnow)
    updated_at: datetime.datetime = Field(default_factory=utcnow)

    @property
    def shown_status(self) -> str:
        """The status the couple chose: looking, contacted, booked or not_selected."""
        return NOT_SELECTED if self.not_selected else self.status


class CoupleVendorQuote(SQLModel, table=True):
    """What the AI read from a vendor's reply the couple pasted in.

    Amounts are integer cents in the reply's own currency, which may be unknown. It's
    the AI's reading, not a confirmed quote: it never changes the vendor's status or
    the budget.
    """
    __tablename__ = "couple_vendor_quotes"
    __table_args__ = (
        CheckConstraint(
            "total_cents IS NULL OR total_cents >= 0", name="ck_couple_vendor_quote_total"
        ),
    )

    id: str = Field(default_factory=generate_uuid_str, primary_key=True)
    vendor_id: str = Field(foreign_key="couple_vendors.id", index=True, ondelete="CASCADE")
    total_cents: Optional[int] = None
    currency: Optional[str] = None
    is_available: Optional[bool] = None
    line_items: List[Dict[str, Any]] = Field(default_factory=list, sa_column=Column(JSON))
    summary: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime.datetime = Field(default_factory=utcnow)
