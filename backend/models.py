"""Tires4Today data model.

Conventions
- UUID primary keys, stable slugs, foreign keys everywhere (no free-text city on shops/offers/leads).
- Money is stored as integer cents (CAD).
- Status columns are VARCHAR + CHECK constraints (easy to extend in a migration).
- is_demo marks hypothetical/testing rows: excluded from production public results and from metrics.
- An offer has NO city column: its installation city is always shop.city_id.
"""
import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    Boolean, CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, JSON, LargeBinary, String, Text,
    UniqueConstraint, Uuid, func, text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

LAUNCH_STATUSES = ("planned", "onboarding", "live", "paused")
SHOP_STATUSES = ("onboarding", "active", "paused", "inactive")
OFFER_STATUSES = ("draft", "active", "inactive")
PHOTO_CONTENT_TYPES = ("image/jpeg", "image/png", "image/webp")
PACKAGE_TYPES = ("pair", "set_of_4")
TIRE_TYPES = ("winter", "all_season", "summer", "performance", "unknown")
# Founding partners get their first completed, fee-bearing installs at $0. Kept beside the
# fee columns because it is a billing term: `intake` quotes it and `visits` applies it.
FOUNDING_FREE_INSTALLS = 2
TIRE_CONDITIONS = ("new", "used")
CURRENT_TIRE_CONDITIONS = ("new", "good", "worn", "damaged", "unknown")
PROSPECT_STATUSES = ("not_contacted", "contacted", "interested", "declined", "converted")
LEAD_STATUSES = ("new", "matched", "quoted", "booked", "completed", "lost", "needs_operator_review")
LEAD_ORIGINS = ("tires4today", "shop_organic")
NEED_TYPES = ("buy_2", "buy_4", "changeover", "repair", "not_sure")
PRIORITIES = ("lowest_price", "known_brand", "quality_used", "fastest_appointment", "best_value")
BUDGETS = ("under_400", "400_600", "600_800", "800_1000", "over_1000", "not_sure")
URGENCIES = ("today", "tomorrow", "this_week", "next_week", "flexible")
CONTACT_METHODS = ("email", "text", "call")
QUOTE_STATUSES = ("draft", "sent", "accepted", "declined", "expired", "superseded")
# A day-before reminder is either sent or skipped with a reason; there is no third state, and a row in
# any other shape would be a half-written count. See `reminders.py` for the reasons and their meaning.
REMINDER_STATUSES = ("sent", "skipped")
# What the driver tapped in the reminder. `another_time` never moves the appointment: it asks for a
# person, because a new time is agreed with the shop and not assigned by a link.
REMINDER_REPLIES = ("coming", "another_time")
PAYMENT_STATUSES = ("pending", "paid", "disputed")
OVERRIDE_TYPES = ("initial_pilot", "five_shop_exception", "combined_market")
SHOP_APPLICATION_STATUSES = ("pending", "approved", "declined")
CHECKIN_RESPONSES = ("installed_as_quoted", "price_changed", "did_not_go", "rescheduled")

# Loyalty, from `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` section 3. Both sets are closed and enforced by
# a CHECK in migration `0033`, so the vocabulary cannot drift into free text: adding an event type is a
# decision that needs a migration, which is the point.
LOYALTY_EVENT_TYPES = (
    "enrolled", "code_issued", "code_tapped", "referral_created", "lead_linked", "install_credited",
    "reward_granted", "reward_suppressed", "reward_adjusted", "self_referral_refused", "member_erased",
)
LOYALTY_ACTORS = ("member", "driver", "shop", "system", "admin")
# Where a referral came from. `pos`, `api` and `import` exist as values before any partner does, because a
# row that cannot say where it came from cannot be audited later.
REFERRAL_SOURCES = ("tap", "pos", "api", "import")
# Which contact field resolved a cross-reference. Never the value itself, which already lives on the lead.
MATCH_BASES = ("email", "phone")


def _in(column: str, values: tuple, nullable: bool = False) -> str:
    listed = ", ".join(f"'{v}'" for v in values)
    clause = f"{column} IN ({listed})"
    return f"({column} IS NULL OR {clause})" if nullable else clause


class Base(DeclarativeBase):
    pass


class Timestamps:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


def pk() -> Mapped[uuid.UUID]:
    return mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


# --------------------------------------------------------------------------- locations

class ProvinceConfig(Base, Timestamps):
    """Province-level settings. Quebec is configured separately from Ontario (Addendum H)."""
    __tablename__ = "province_configs"

    code: Mapped[str] = mapped_column(String(2), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    country_code: Mapped[str] = mapped_column(String(2), default="CA")
    default_locale: Mapped[str] = mapped_column(String(10))
    supported_locales: Mapped[list[str]] = mapped_column(ARRAY(String(10)))
    # e.g. [{"name": "HST", "rate": "0.13"}] - display/disclosure only until verified by Sam.
    tax_components: Mapped[list] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    # Placeholders until Sam verifies them. Never shown publicly as a tax breakdown.
    tax_components_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    tax_config_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    disclosure_notes: Mapped[Optional[str]] = mapped_column(Text)
    consent_wording_approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    privacy_wording_approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    content_approved_by: Mapped[Optional[str]] = mapped_column(String(120))


class MarketGroup(Base, Timestamps):
    """Prospecting / reporting group. NOT a proximity or routing concept."""
    __tablename__ = "market_groups"
    __table_args__ = (
        CheckConstraint("tier BETWEEN 1 AND 4", name="ck_market_groups_tier"),
        CheckConstraint("planning_prospect_count >= 0", name="ck_market_groups_count"),
    )

    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120), unique=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    tier: Mapped[int] = mapped_column(Integer)
    priority_order: Mapped[int] = mapped_column(Integer, unique=True)
    # Supplied planning figure for the WHOLE group. Never a partner count, never per-city.
    planning_prospect_count: Mapped[int] = mapped_column(Integer, default=0)
    count_source: Mapped[Optional[str]] = mapped_column(String(200))
    count_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    cities: Mapped[list["City"]] = relationship(back_populates="market_group", order_by="City.sort_order")


class City(Base, Timestamps):
    __tablename__ = "cities"
    __table_args__ = (
        CheckConstraint(_in("launch_status", LAUNCH_STATUSES), name="ck_cities_launch_status"),
        # launched_at only exists for cities that are (or were) live.
        CheckConstraint("launched_at IS NULL OR launch_status IN ('live', 'paused')",
                        name="ck_cities_launched_at"),
        # A city cannot go live without a recorded approval (never automatic).
        CheckConstraint(
            "launch_status <> 'live' OR (launch_approved_by IS NOT NULL AND launch_approved_at IS NOT NULL "
            "AND launched_at IS NOT NULL)",
            name="ck_cities_live_requires_approval",
        ),
        Index("ix_cities_market_group_id", "market_group_id"),
        Index("ix_cities_launch_status", "launch_status"),
    )

    id: Mapped[uuid.UUID] = pk()
    market_group_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("market_groups.id", ondelete="RESTRICT"))
    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(120), unique=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    province_code: Mapped[str] = mapped_column(ForeignKey("province_configs.code", ondelete="RESTRICT"))
    country_code: Mapped[str] = mapped_column(String(2), default="CA")
    timezone: Mapped[str] = mapped_column(String(64))
    default_locale: Mapped[str] = mapped_column(String(10))
    supported_locales: Mapped[list[str]] = mapped_column(ARRAY(String(10)))
    launch_status: Mapped[str] = mapped_column(String(20), default="planned", server_default="planned")
    public_listing_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    # Per-page SEO control: indexable only if true AND live AND site-wide indexing is enabled.
    seo_indexable: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    launched_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    launch_approved_by: Mapped[Optional[str]] = mapped_column(String(120))
    launch_approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    market_group: Mapped[MarketGroup] = relationship(back_populates="cities")
    subareas: Mapped[list["LocationSubarea"]] = relationship(back_populates="city", order_by="LocationSubarea.name")


class LocationSubarea(Base, Timestamps):
    """Narrowing filter inside a city (e.g. North York in Toronto). Never a launch city."""
    __tablename__ = "location_subareas"
    __table_args__ = (UniqueConstraint("city_id", "slug", name="uq_location_subareas_city_slug"),)

    id: Mapped[uuid.UUID] = pk()
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(120))
    aliases: Mapped[list[str]] = mapped_column(ARRAY(String(120)), server_default=text("'{}'"))

    city: Mapped[City] = relationship(back_populates="subareas")


class ExpansionOverride(Base):
    """Sam-approved exception to the expansion gate (5 active partners + 10 installs/week)."""
    __tablename__ = "expansion_overrides"
    __table_args__ = (CheckConstraint(_in("override_type", OVERRIDE_TYPES), name="ck_expansion_overrides_type"),)

    id: Mapped[uuid.UUID] = pk()
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), index=True)
    override_type: Mapped[str] = mapped_column(String(30))
    approved_by: Mapped[str] = mapped_column(String(120))
    approved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reason: Mapped[str] = mapped_column(Text)
    measurement_scope: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# --------------------------------------------------------------------------- shops, offers, prospects

class Shop(Base, Timestamps):
    """An onboarded partner (or a clearly flagged demo shop). Prospects live in `prospects`."""
    __tablename__ = "shops"
    __table_args__ = (
        CheckConstraint(_in("status", SHOP_STATUSES), name="ck_shops_status"),
        CheckConstraint("install_capacity_per_day IS NULL OR install_capacity_per_day >= 0", name="ck_shops_capacity"),
        CheckConstraint("offer_slot_limit >= 2 AND offer_slot_limit % 2 = 0", name="ck_shops_offer_slots"),
        Index("ix_shops_city_status", "city_id", "status"),
    )

    id: Mapped[uuid.UUID] = pk()
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="RESTRICT"))
    subarea_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("location_subareas.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(160))
    slug: Mapped[str] = mapped_column(String(160), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="onboarding", server_default="onboarding")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    address: Mapped[Optional[str]] = mapped_column(String(240))
    postal_code: Mapped[Optional[str]] = mapped_column(String(12))
    # Coordinates stay NULL until real ones exist; no distance filter is claimed without them.
    latitude: Mapped[Optional[str]] = mapped_column(String(20))
    longitude: Mapped[Optional[str]] = mapped_column(String(20))
    phone: Mapped[Optional[str]] = mapped_column(String(32))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    payment_email: Mapped[Optional[str]] = mapped_column(String(200))
    counter_contact_name: Mapped[Optional[str]] = mapped_column(String(120))
    sells_used_tires: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    install_capacity_per_day: Mapped[Optional[int]] = mapped_column(Integer)
    top_sizes: Mapped[list[str]] = mapped_column(ARRAY(String(20)), server_default=text("'{}'"))
    # The listing a shop gets: four prices, which the capacity helper splits evenly between the two
    # packages (two pairs, two sets of four). More is a paid addition, not a code change.
    offer_slot_limit: Mapped[int] = mapped_column(Integer, default=4, server_default=text("4"))
    referral_fee_set_cents: Mapped[int] = mapped_column(Integer, default=3500, server_default=text("3500"))
    referral_fee_pair_cents: Mapped[int] = mapped_column(Integer, default=2000, server_default=text("2000"))
    # Off unless an operator turns it on, so no shop is enrolled in the founding offer by
    # accident. See `visits.founding_free_installs_left` for what it waives.
    founding_partner: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    approved_by: Mapped[Optional[str]] = mapped_column(String(120))
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    # The shop's own link. No account, no password: whoever holds the token is the shop, exactly like a
    # driver's quote link. Issued by the operator, rotatable, and stored only as a random string.
    # When this shop last received its receipt. Only the send stamps it, and only on success, so a
    # failed delivery leaves the shop due for the next run rather than silently skipped.
    receipt_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    intake_token: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    intake_issued_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    intake_last_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    # When this shop first became visible to drivers. Written once, by offers.maybe_activate, when the
    # three facts that make a listing real are all true (one fresh confirmed price, capacity, address).
    # The operator screen reads it so "went live" is a fact with a time, not a memory.
    went_live_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    # The switch ONBOARDING_SHOPS.md Beat 3 and PROPOSAL_SHOP_NUDGES.md 3.1 both assume: reminders are
    # on by default because a shop that agreed to list four prices has agreed to be told when one lapses.
    # It never gates the weekly numbers email, only the reminders.
    nudge_opt_in: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    # The shop's own two numbers, asked in beat 1 before we say anything (ONBOARDING_SHOPS.md). They are
    # used only to reflect the shop's arithmetic back to it - never as a projection and never shown to a
    # driver. Null means the shop skipped the question, which costs it nothing.
    avg_set_cents: Mapped[Optional[int]] = mapped_column(Integer)
    wanted_sets_week: Mapped[Optional[int]] = mapped_column(Integer)
    # 0 not started, 1-4 the beat they are on, 5 done. Monotonic, so reopening the link resumes.
    onboarding_step: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))

    city: Mapped[City] = relationship()
    subarea: Mapped[Optional["LocationSubarea"]] = relationship()
    offers: Mapped[list["ShopOffer"]] = relationship(back_populates="shop")


class ShopServiceCity(Base):
    """Extra cities a shop explicitly agrees to serve. Sharing a market group grants nothing."""
    __tablename__ = "shop_service_cities"

    shop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"), primary_key=True)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), primary_key=True)


class ShopOffer(Base, Timestamps):
    __tablename__ = "shop_offers"
    __table_args__ = (
        CheckConstraint(_in("status", OFFER_STATUSES), name="ck_shop_offers_status"),
        CheckConstraint(_in("package_type", PACKAGE_TYPES), name="ck_shop_offers_package"),
        CheckConstraint(_in("tire_type", TIRE_TYPES), name="ck_shop_offers_tire_type"),
        CheckConstraint(_in("condition", TIRE_CONDITIONS), name="ck_shop_offers_condition"),
        CheckConstraint("price_all_in_cents > 0", name="ck_shop_offers_price"),
        CheckConstraint(
            "(package_type = 'pair' AND tire_count = 2) OR (package_type = 'set_of_4' AND tire_count = 4)",
            name="ck_shop_offers_tire_count",
        ),
        # "All-in" is a promise: an offer may only be active if every component is included.
        CheckConstraint(
            "status <> 'active' OR (includes_tires AND includes_mounting AND includes_balancing "
            "AND includes_disposal AND includes_taxes)",
            name="ck_shop_offers_all_in",
        ),
        Index("ix_shop_offers_shop_status", "shop_id", "status"),
        # These existing indexes are created by migration 0005; keep metadata in sync.
        Index("ix_shop_offers_public_fresh", "status", "package_type", "confirmed_at", "valid_until"),
        Index("ix_shop_offers_sizes", "tire_sizes", postgresql_using="gin"),
        # Race-proof duplicate protection (migration 0003): one active offer per combination.
        Index("uq_shop_offers_active_combo", "shop_id", text("(tire_sizes[1])"), "package_type", "brand_tier",
              "condition", unique=True, postgresql_where=text("status = 'active'")),
        # A shop's composer owns one key per submission, so a save retried after a lost response
        # returns the price it already created instead of creating a second one.
        Index("uq_shop_offers_submission_key", "shop_id", "submission_key", unique=True,
              postgresql_where=text("submission_key IS NOT NULL")),
    )

    id: Mapped[uuid.UUID] = pk()
    shop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"))
    package_type: Mapped[str] = mapped_column(String(20))
    tire_count: Mapped[int] = mapped_column(Integer)
    brand: Mapped[str] = mapped_column(String(80))
    brand_tier: Mapped[Optional[str]] = mapped_column(String(40))
    tire_type: Mapped[str] = mapped_column(String(20), default="unknown", server_default="unknown")
    condition: Mapped[str] = mapped_column(String(10), default="new", server_default="new")
    tire_sizes: Mapped[list[str]] = mapped_column(ARRAY(String(20)), server_default=text("'{}'"))
    price_all_in_cents: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="CAD", server_default="CAD")
    includes_tires: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    includes_mounting: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    includes_balancing: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    includes_disposal: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    includes_taxes: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    availability_note: Mapped[Optional[str]] = mapped_column(String(200))
    # Client-generated for the shop composer's one submission; null for CSV, admin and migrated rows.
    submission_key: Mapped[Optional[str]] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    valid_from: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    # Freshness. `confirmed_at` is the last moment the shop stood behind this exact price, and
    # `price_week_start` is the Monday of the week that confirmation belongs to. A price nobody has
    # confirmed this week does not belong on a driver's screen.
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    price_week_start: Mapped[Optional[date]] = mapped_column(Date)
    confirmed_via: Mapped[Optional[str]] = mapped_column(String(20))

    shop: Mapped[Shop] = relationship(back_populates="offers")
    photos: Mapped[list["OfferPhoto"]] = relationship(
        back_populates="offer", order_by="OfferPhoto.position", cascade="all, delete-orphan",
        lazy="selectin",
    )


class OfferPhoto(Base, Timestamps):
    """A photograph the shop sent with an offer: what the driver is actually choosing between.

    The bytes live in the row, not on disk: the app has no durable volume anywhere it is deployed, so a
    file path would be a broken image the first time the container restarted. That is a deliberate
    trade - the row is bounded (below), served with an immutable cache header and an ETag, and the whole
    thing can move to object storage later without changing what the driver or the operator sees.

    A shop sends 3 to 11 pictures; 3 is the floor for an offer to look credible, 11 the ceiling because
    past that the strip stops being something a person scrolls. Fewer than 3 is allowed and flagged in
    the admin list rather than blocked, because a real shop's first upload is often partial and the
    operator should see that rather than a refusal that loses the pictures.
    """
    __tablename__ = "offer_photos"
    __table_args__ = (
        CheckConstraint("position >= 1 AND position <= 11", name="ck_offer_photos_position"),
        CheckConstraint("byte_size > 0 AND byte_size <= 2000000", name="ck_offer_photos_size"),
        CheckConstraint(_in("content_type", PHOTO_CONTENT_TYPES), name="ck_offer_photos_content_type"),
        CheckConstraint("width > 0 AND height > 0", name="ck_offer_photos_dimensions"),
        # Deferred so a delete or a reorder can shuffle positions inside one transaction without
        # tripping over a half-applied order.
        UniqueConstraint("offer_id", "position", name="uq_offer_photos_position",
                         deferrable=True, initially="DEFERRED"),
        UniqueConstraint("offer_id", "sha256", name="uq_offer_photos_digest"),
        Index("ix_offer_photos_offer", "offer_id", "position"),
    )

    id: Mapped[uuid.UUID] = pk()
    offer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shop_offers.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(Integer)  # 1 is the picture the driver sees first
    content_type: Mapped[str] = mapped_column(String(30))
    byte_size: Mapped[int] = mapped_column(Integer)
    width: Mapped[int] = mapped_column(Integer)
    height: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    caption: Mapped[Optional[str]] = mapped_column(String(120))
    data: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)

    offer: Mapped[ShopOffer] = relationship(back_populates="photos")


class Prospect(Base, Timestamps):
    """A shop we may call. Imported from a real list; never created from planning counts."""
    __tablename__ = "prospects"
    __table_args__ = (
        CheckConstraint(_in("contact_status", PROSPECT_STATUSES), name="ck_prospects_status"),
        Index("ix_prospects_city_status", "city_id", "contact_status"),
    )

    id: Mapped[uuid.UUID] = pk()
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="RESTRICT"))
    subarea_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("location_subareas.id", ondelete="SET NULL"))
    business_name: Mapped[str] = mapped_column(String(200))
    address: Mapped[Optional[str]] = mapped_column(String(240))
    phone: Mapped[Optional[str]] = mapped_column(String(32))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    website: Mapped[Optional[str]] = mapped_column(String(300))
    import_source: Mapped[Optional[str]] = mapped_column(String(200))
    contact_status: Mapped[str] = mapped_column(String(20), default="not_contacted", server_default="not_contacted")
    last_contacted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    converted_shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shops.id", ondelete="SET NULL"))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    notes: Mapped[Optional[str]] = mapped_column(Text)


# --------------------------------------------------------------------------- leads, quotes, installs

class Lead(Base, Timestamps):
    __tablename__ = "leads"
    __table_args__ = (
        CheckConstraint(_in("status", LEAD_STATUSES), name="ck_leads_status"),
        CheckConstraint(_in("lead_origin", LEAD_ORIGINS), name="ck_leads_origin"),
        CheckConstraint(_in("need_type", NEED_TYPES), name="ck_leads_need_type"),
        CheckConstraint(_in("tire_type", TIRE_TYPES, nullable=True), name="ck_leads_tire_type"),
        CheckConstraint(_in("current_tire_condition", CURRENT_TIRE_CONDITIONS, nullable=True), name="ck_leads_tire_condition"),
        CheckConstraint(_in("priority", PRIORITIES, nullable=True), name="ck_leads_priority"),
        CheckConstraint(_in("budget", BUDGETS, nullable=True), name="ck_leads_budget"),
        CheckConstraint(_in("urgency", URGENCIES, nullable=True), name="ck_leads_urgency"),
        CheckConstraint(_in("preferred_contact_method", CONTACT_METHODS), name="ck_leads_contact_method"),
        # A lead must be reachable somehow. Email alone is enough; a phone number alone is enough.
        CheckConstraint("phone IS NOT NULL OR email IS NOT NULL", name="ck_leads_reachable"),
        CheckConstraint("consent_given", name="ck_leads_consent_required"),
        CheckConstraint(_in("checkin_response", CHECKIN_RESPONSES, nullable=True), name="ck_leads_checkin_response"),
        Index("ix_leads_requested_city_status", "requested_city_id", "status"),
        Index("ix_leads_assigned_shop", "assigned_shop_id"),
        Index("ix_leads_created_at", "created_at"),
        Index("ix_leads_phone", "phone"),
    )

    id: Mapped[uuid.UUID] = pk()
    # Client-generated key: resubmitting / refreshing can never create a second lead.
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(30), default="new", server_default="new")
    # shop_organic leads are never counted as Tires4Today referrals.
    lead_origin: Mapped[str] = mapped_column(String(20), default="tires4today", server_default="tires4today")
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))

    # Four separate location concepts (Addendum B).
    requested_city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="RESTRICT"))
    requested_subarea_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("location_subareas.id", ondelete="SET NULL"))
    landing_city_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("cities.id", ondelete="SET NULL"))
    driver_postal_code: Mapped[Optional[str]] = mapped_column(String(12))
    driver_location_text: Mapped[Optional[str]] = mapped_column(String(160))
    # Preference for operator review only - not an enforced radius.
    travel_radius_km: Mapped[Optional[int]] = mapped_column(Integer)

    need_type: Mapped[str] = mapped_column(String(20))
    needs_new_tires: Mapped[Optional[bool]] = mapped_column(Boolean)
    issue_description: Mapped[Optional[str]] = mapped_column(Text)
    guidance_needed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))

    vehicle_year: Mapped[Optional[int]] = mapped_column(Integer)
    vehicle_make: Mapped[Optional[str]] = mapped_column(String(80))
    vehicle_model: Mapped[Optional[str]] = mapped_column(String(80))
    vehicle_trim: Mapped[Optional[str]] = mapped_column(String(120))
    tire_size: Mapped[Optional[str]] = mapped_column(String(40))
    tire_size_normalized: Mapped[Optional[str]] = mapped_column(String(20), index=True)
    tire_size_source: Mapped[Optional[str]] = mapped_column(String(10))
    tire_type: Mapped[Optional[str]] = mapped_column(String(20))
    current_tire_condition: Mapped[Optional[str]] = mapped_column(String(20))

    priority: Mapped[Optional[str]] = mapped_column(String(30))
    budget: Mapped[Optional[str]] = mapped_column(String(20))
    urgency: Mapped[Optional[str]] = mapped_column(String(20))

    # Contact details are optional individually and required collectively: email alone is the
    # default path, a mobile number is only asked for when the driver wants a text or a call.
    first_name: Mapped[Optional[str]] = mapped_column(String(80))
    phone: Mapped[Optional[str]] = mapped_column(String(32))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    preferred_contact_method: Mapped[str] = mapped_column(String(10), default="email", server_default="email")
    consent_given: Mapped[bool] = mapped_column(Boolean)
    consent_text: Mapped[str] = mapped_column(Text)
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Separate optional CASL express opt-in for seasonal promos, Rack Drops & matched offers.
    marketing_opt_in: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    marketing_opt_in_text: Mapped[Optional[str]] = mapped_column(Text)
    marketing_opt_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    marketing_opt_in_source: Mapped[Optional[str]] = mapped_column(String(40))
    # The "also include used tires" tick. A buying preference, so it is never written to
    # `current_tire_condition`, which records the state of the tires already on the car.
    wants_used_tires: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    locale: Mapped[str] = mapped_column(String(10), default="en-CA", server_default="en-CA")
    notes: Mapped[Optional[str]] = mapped_column(Text)

    # Original attribution: written once at creation, never overwritten by later city changes.
    attr_city: Mapped[Optional[str]] = mapped_column(String(120))
    attr_source: Mapped[Optional[str]] = mapped_column(String(200))
    attr_campaign: Mapped[Optional[str]] = mapped_column(String(200))
    attr_shop: Mapped[Optional[str]] = mapped_column(String(160))
    attr_package: Mapped[Optional[str]] = mapped_column(String(120))
    attr_price: Mapped[Optional[str]] = mapped_column(String(40))
    utm_source: Mapped[Optional[str]] = mapped_column(String(200))
    utm_medium: Mapped[Optional[str]] = mapped_column(String(200))
    utm_campaign: Mapped[Optional[str]] = mapped_column(String(200))
    referrer_url: Mapped[Optional[str]] = mapped_column(Text)
    landing_url: Mapped[Optional[str]] = mapped_column(Text)
    attribution_raw: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))

    # Routing.
    shop_link_shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shops.id", ondelete="SET NULL"))
    selected_offer_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shop_offers.id", ondelete="SET NULL"))
    selected_offer_snapshot: Mapped[Optional[dict]] = mapped_column(JSONB)
    assigned_shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shops.id", ondelete="SET NULL"))
    # The desk's actual choice, distinct from the driver's original selection.
    assigned_offer_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shop_offers.id", ondelete="SET NULL"))
    routing_reason: Mapped[Optional[str]] = mapped_column(String(40))
    shop_alert_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    # The shop's own reply link: minted when the ask is sent, and reaching exactly this lead. No
    # account and no password - the token is the credential, the same model as the intake and quote
    # links. It can record an answer and nothing else.
    ask_reply_token: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    # When the driver last asked us to re-confirm a price that had aged. Sorted on by the desk, and
    # the cooldown that stops the same quote ringing the bell every hour.
    recheck_requested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    shop_confirmed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    # `none_as_null` because this column is cleared on a cross-shop reassignment: without it a SQL
    # None would be stored as JSON `null`, and the `IS NULL` filters that decide what reaches the
    # shop's counter page would read a cleared answer as still recorded.
    shop_confirmation: Mapped[Optional[dict]] = mapped_column(JSONB(none_as_null=True))
    lost_reason: Mapped[Optional[str]] = mapped_column(String(200))

    # Release. Set once, by the desk, at the moment the visit is booked: it is what turns a quote
    # that names a set and a price into directions. Before it exists the driver's page carries the
    # city and the general area and nothing that identifies the shop, because a driver who knows the
    # street can walk in before the shop is expecting them and the referral cannot be tied to a visit.
    released_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    # The short code the driver says at the counter, and the shop reads on the booking notice. Unique
    # so two drivers can never arrive with the same one; null until release.
    arrival_reference: Mapped[Optional[str]] = mapped_column(String(16), unique=True)

    # 24-hour post-visit driver check-in (anti-circumvention & price-integrity loop).
    checkin_token: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    checkin_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    checkin_response: Mapped[Optional[str]] = mapped_column(String(30))
    checkin_responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    checkin_note: Mapped[Optional[str]] = mapped_column(String(400))

    # Two location concepts need explicit foreign keys; both point at cities.
    requested_city: Mapped["City"] = relationship(foreign_keys=[requested_city_id])
    landing_city: Mapped[Optional["City"]] = relationship(foreign_keys=[landing_city_id])


class LeadAdditionalCity(Base):
    """Nearby cities the driver explicitly opted into. Never inferred from market groups."""
    __tablename__ = "lead_additional_cities"

    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), primary_key=True)
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"), primary_key=True)


class LeadEvent(Base):
    """Append-only audit / booking trail for a lead."""
    __tablename__ = "lead_events"
    __table_args__ = (Index("ix_lead_events_lead_created", "lead_id", "created_at"),)

    id: Mapped[uuid.UUID] = pk()
    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"))
    event_type: Mapped[str] = mapped_column(String(60))
    actor: Mapped[Optional[str]] = mapped_column(String(120))
    notes: Mapped[Optional[str]] = mapped_column(Text)
    payload: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmailOutbox(Base):
    """A message that must still leave when the caller, the process or the provider has a bad minute.

    The row is written in the same transaction as the fact it reports - a booking release - so the
    booking and the intention to tell the driver cannot disagree. Nothing is composed here: subject and
    body arrive finished, so the worker never needs the request that created them. Delivery is
    at-least-once by construction; see docs/TRANSACTIONAL_OUTBOX_PLAN.md for what that admits.
    """
    __tablename__ = "email_outbox"
    __table_args__ = (
        Index("ix_email_outbox_due", "next_attempt_at",
              postgresql_where=text("completed_at IS NULL AND failed_at IS NULL")),
        Index("ix_email_outbox_lead_id", "lead_id"),
    )

    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(40))
    audience: Mapped[str] = mapped_column(String(10))
    to_address: Mapped[str] = mapped_column(String(200), default="", server_default="")
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    dedupe_key: Mapped[Optional[str]] = mapped_column(String(200))
    lead_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("leads.id", ondelete="CASCADE"))
    shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("shops.id", ondelete="SET NULL"))
    # The one email_messages row this queue entry owns. The worker updates it; it never writes a
    # second row for the same message, so the desk log cannot show two versions of one send.
    email_message_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("email_messages.id", ondelete="SET NULL"))
    payload: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_error: Mapped[Optional[str]] = mapped_column(String(200))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    failed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class LeadNotificationJob(Base):
    """Durable handoff for a newly captured lead; one row per lead."""
    __tablename__ = "lead_notification_jobs"
    __table_args__ = (Index("ix_lead_notification_jobs_pending", "next_attempt_at",
                            postgresql_where=text("completed_at IS NULL")),)

    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"), default=0)
    last_error: Mapped[Optional[str]] = mapped_column(String(200))


class DriverFollowup(Base):
    """Committed outbox + durable human-contact task for one unavailable answer."""
    __tablename__ = "driver_followups"
    __table_args__ = (Index("ix_driver_followups_pending", "next_attempt_at",
                            postgresql_where=text("resolved_at IS NULL")),)

    id: Mapped[uuid.UUID] = pk()
    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"))
    shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shops.id", ondelete="SET NULL"))
    was_booked: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    asked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    resolution: Mapped[Optional[str]] = mapped_column(String(30))
    resolved_by: Mapped[Optional[str]] = mapped_column(String(120))
    resolution_note: Mapped[Optional[str]] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    last_error: Mapped[Optional[str]] = mapped_column(String(200))


class Quote(Base, Timestamps):
    __tablename__ = "quotes"
    __table_args__ = (
        CheckConstraint(_in("status", QUOTE_STATUSES), name="ck_quotes_status"),
        CheckConstraint(_in("package_type", PACKAGE_TYPES), name="ck_quotes_package"),
        CheckConstraint(_in("condition", TIRE_CONDITIONS), name="ck_quotes_condition"),
        CheckConstraint("price_all_in_cents > 0", name="ck_quotes_price"),
        # A sent quote always carries its 72-hour expiry.
        CheckConstraint("sent_at IS NULL OR expires_at IS NOT NULL", name="ck_quotes_expiry"),
        Index("ix_quotes_lead", "lead_id"),
        Index("ix_quotes_shop_status", "shop_id", "status"),
    )

    id: Mapped[uuid.UUID] = pk()
    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"))
    shop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shops.id", ondelete="RESTRICT"))
    offer_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shop_offers.id", ondelete="SET NULL"))
    public_token: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="draft", server_default="draft")
    package_type: Mapped[str] = mapped_column(String(20))
    tire_count: Mapped[int] = mapped_column(Integer)
    brand: Mapped[str] = mapped_column(String(80))
    condition: Mapped[str] = mapped_column(String(10))
    tire_size: Mapped[str] = mapped_column(String(40))
    price_all_in_cents: Mapped[int] = mapped_column(Integer)
    appointment_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    counter_contact_name: Mapped[Optional[str]] = mapped_column(String(120))
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


EMAIL_STATUSES = ("queued", "sent", "failed", "held", "skipped", "suppressed")
# `queued` is the only status a machine may hold for a while: the message is committed and waiting for
# the outbox worker, which is the difference between "we intend to send this" and "we tried". See 0032.
# The nudges with a trigger in the database. `price_not_showing` was added for the shop that posts a
# price but never activates: nothing surfaced that its price was invisible. One more - "you never opened
# your welcome email and it is tomorrow" - is deliberately absent: the welcome message already carries the
# link and the promise, and a second copy of it would be a nag carrying nothing new.
NUDGE_KINDS = ("first_price_missing", "request_waiting", "dormant", "price_not_showing")
NUDGE_OUTCOMES = ("sent", "failed", "held", "skipped", "suppressed")

# `scheduler` starts scheduled receipt/nudge runs only. `agent` is a named AI/automation assistant
# account: it can read desk/agent briefings and execute bounded, audited triage actions attributed to
# its own account name, while owner-only gates (accounts, email settings) remain closed (403).
ADMIN_ROLES = ("owner", "operator", "scheduler", "agent")
# Two front doors and two kinds of one-time link. A shop's link lands on its own page; an admin's
# mints a short session, so an emailed link never carries the long-lived account token.
ACCESS_PURPOSES = ("admin", "shop")
ACCESS_VIA = ("link", "token")


class AdminUser(Base, Timestamps):
    """A named person who works the desk.

    One shared ADMIN_TOKEN means every action is attributed to nobody and revoking one laptop means
    changing the password for everyone. An account is a name, a role and a token that can be revoked
    on its own.

    The token itself is never stored: only its SHA-256, and the last four characters so a person can
    recognise their own row. A leaked database therefore cannot be replayed against the admin API.
    """

    __tablename__ = "admin_users"
    __table_args__ = (
        CheckConstraint(_in("role", ADMIN_ROLES), name="ck_admin_users_role"),
        Index("ix_admin_users_token_hash", "token_hash", unique=True),
    )

    id: Mapped[uuid.UUID] = pk()
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    # owner can create and revoke accounts; operator can work the desk but not hand out access.
    role: Mapped[str] = mapped_column(String(20), default="operator", server_default="operator")
    token_hash: Mapped[str] = mapped_column(String(64))
    token_hint: Mapped[str] = mapped_column(String(8))
    created_by: Mapped[Optional[str]] = mapped_column(String(120))
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class AdminSession(Base, Timestamps):
    """One signed-in tab, from an emailed link, with an ending.

    The account token is shown once and stored as a hash, which is right for a credential a person keeps.
    A link in an email is different: it sits in an inbox, it gets forwarded, and it is read on a phone that
    may be lost. So a sign-in link is exchanged for this row's token instead - 12 hours, revocable, and it
    names the same person, so `lead_events` still says who did the work.

    Nothing here replaces the account token. A person who has one keeps using it; a person who does not
    gets a link. Revoking the account stops both, because every read of a session joins the account and
    refuses a revoked one.
    """

    __tablename__ = "admin_sessions"
    __table_args__ = (
        Index("ix_admin_sessions_token_hash", "token_hash", unique=True),
        Index("ix_admin_sessions_user", "admin_user_id"),
        CheckConstraint(_in("via", ACCESS_VIA), name="ck_admin_sessions_via"),
    )

    id: Mapped[uuid.UUID] = pk()
    admin_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("admin_users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64))
    via: Mapped[str] = mapped_column(String(10), default="link", server_default="link")
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class AccessLink(Base, Timestamps):
    """One request for a way in, and the single use it is allowed.

    Created when somebody asks for a link, spent the moment it is opened, and kept afterwards so the
    question "was this link used, and when" has an answer. The token is stored as a SHA-256, never in
    clear: a leaked copy of this table cannot sign anybody in.

    A shop's link is not here. A shop already has a permanent link, so asking for it again is a re-send
    of that link, not a new credential - one less thing to go stale.
    """

    __tablename__ = "access_links"
    __table_args__ = (
        Index("ix_access_links_token_hash", "token_hash", unique=True),
        Index("ix_access_links_email_created", "email", "created_at"),
        CheckConstraint(_in("purpose", ACCESS_PURPOSES), name="ck_access_links_purpose"),
    )

    id: Mapped[uuid.UUID] = pk()
    purpose: Mapped[str] = mapped_column(String(10))
    email: Mapped[str] = mapped_column(String(200))
    admin_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("admin_users.id", ondelete="SET NULL"))
    token_hash: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class ShopNudge(Base, Timestamps):
    """One nudge the product evaluated for one shop, and what it did about it.

    The list is the point, not a status flag. `kind` says which of the three triggers fired, `outcome`
    says whether anything left, and `reason` holds the sentence an operator would need - "a driver asked
    11 hours ago and the price for that size has lapsed". `payload` keeps the handful of facts the
    decision was made from, so a decision can be re-read later without re-deriving it from rows that have
    since moved on.

    It is also the idempotency guard: one row per kind per shop per period. See migration `0016`.
    """

    __tablename__ = "shop_nudges"
    __table_args__ = (
        CheckConstraint(_in("kind", NUDGE_KINDS), name="ck_shop_nudges_kind"),
        CheckConstraint(_in("outcome", NUDGE_OUTCOMES), name="ck_shop_nudges_outcome"),
        Index("ix_shop_nudges_shop_created", "shop_id", "created_at"),
        Index("ix_shop_nudges_kind", "kind"),
    )

    id: Mapped[uuid.UUID] = pk()
    shop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"))
    kind: Mapped[str] = mapped_column(String(40))
    outcome: Mapped[str] = mapped_column(String(20))
    reason: Mapped[Optional[str]] = mapped_column(String(200))
    subject: Mapped[Optional[str]] = mapped_column(String(300))
    payload: Mapped[dict] = mapped_column(JSON, default=dict, server_default=text("'{}'"))

    shop: Mapped["Shop"] = relationship()


class OutreachSuppression(Base):
    """One address that asked us to stop outreach, with where the request came from.

    Rows are append-only history: releasing a suppression stamps `released_at` instead of deleting it,
    and a later request creates a new row. The partial unique index keeps at most one active row per
    address, so enforcement is a single lookup and the record still answers who stopped what, when,
    and on what evidence.
    """

    __tablename__ = "outreach_suppressions"
    __table_args__ = (
        Index("uq_outreach_suppressions_active_email", "email", unique=True,
              postgresql_where=text("released_at IS NULL")),
        Index("ix_outreach_suppressions_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = pk()
    email: Mapped[str] = mapped_column(String(320))
    reason: Mapped[str] = mapped_column(String(40))
    source: Mapped[str] = mapped_column(String(40))
    source_detail: Mapped[Optional[str]] = mapped_column(String(200))
    note: Mapped[Optional[str]] = mapped_column(Text)
    created_by: Mapped[Optional[str]] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    released_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    released_by: Mapped[Optional[str]] = mapped_column(String(120))
    release_note: Mapped[Optional[str]] = mapped_column(Text)


class EmailMessage(Base, Timestamps):
    """One composed email, kept whether or not a transport delivered it.

    The transport in `notifications` decides how a message leaves, and silently forgets it. This row is
    the memory around that call: who it was for, what it said, and what happened. It exists because the
    product now writes to shops, and "we sent that last Tuesday" has to be checkable by a person; see
    migration `0015`. Nothing resends from here - it is a record, not a queue.

    `held` is the status that earns the table its keep: a message composed while SMTP is unset is kept in
    full rather than dropped, so the day the mailbox exists the desk can see exactly what a shop would
    have received. `dedupe_key` makes a two-tap send one row.
    """

    __tablename__ = "email_messages"
    __table_args__ = (
        CheckConstraint(_in("status", EMAIL_STATUSES), name="ck_email_messages_status"),
        CheckConstraint(_in("audience", ("shop", "admin", "driver")), name="ck_email_messages_audience"),
        Index("ix_email_messages_created_at", "created_at"),
        Index("ix_email_messages_shop_id", "shop_id"),
        Index("ix_email_messages_lead_id", "lead_id"),
        Index("ix_email_messages_kind", "kind"),
        Index("uq_email_messages_dedupe", "kind", "dedupe_key", unique=True,
              postgresql_where=text("dedupe_key IS NOT NULL")),
    )

    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(40))
    audience: Mapped[str] = mapped_column(String(10))
    shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("shops.id", ondelete="SET NULL"))
    lead_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("leads.id", ondelete="SET NULL"))
    to_address: Mapped[str] = mapped_column(String(200), default="", server_default="")
    subject: Mapped[str] = mapped_column(String(300))
    body: Mapped[str] = mapped_column(Text, default="", server_default="")
    status: Mapped[str] = mapped_column(String(12))
    transport: Mapped[Optional[str]] = mapped_column(String(12))
    error: Mapped[Optional[str]] = mapped_column(String(200))
    dedupe_key: Mapped[Optional[str]] = mapped_column(String(200))
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class Install(Base, Timestamps):
    __tablename__ = "installs"
    __table_args__ = (
        CheckConstraint(_in("payment_status", PAYMENT_STATUSES), name="ck_installs_payment_status"),
        CheckConstraint(_in("package_type", PACKAGE_TYPES), name="ck_installs_package"),
        CheckConstraint("referral_fee_cents >= 0", name="ck_installs_fee"),
        Index("ix_installs_shop_week", "shop_id", "statement_week_start"),
        Index("ix_installs_payment_status", "payment_status"),
    )

    id: Mapped[uuid.UUID] = pk()
    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="RESTRICT"), unique=True)
    quote_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("quotes.id", ondelete="RESTRICT"), unique=True)
    shop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shops.id", ondelete="RESTRICT"))
    package_type: Mapped[str] = mapped_column(String(20))
    tire_size: Mapped[str] = mapped_column(String(40))
    install_value_cents: Mapped[int] = mapped_column(Integer)
    referral_fee_cents: Mapped[int] = mapped_column(Integer)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    statement_week_start: Mapped[date] = mapped_column(Date)
    payment_status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    # True when the fee was waived under the founding offer, so the promise can be counted
    # instead of guessed at from a $0 fee.
    founding_free_install: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    notes: Mapped[Optional[str]] = mapped_column(Text)


class AppointmentReminder(Base, Timestamps):
    """One row per appointment the reminder clock has considered: sent, or skipped with its reason.

    The unique `quote_id` is the whole "never sent twice" guarantee: a second attempt collides instead
    of sending again. `moment_at` records when the reminder was due, so a late send can be told from an
    on-time one, and `reply` records what the driver tapped without touching the appointment.
    """
    __tablename__ = "appointment_reminders"
    __table_args__ = (
        CheckConstraint(_in("status", REMINDER_STATUSES), name="ck_reminders_status"),
        CheckConstraint(f"reply IS NULL OR reply IN {REMINDER_REPLIES}", name="ck_reminders_reply"),
        Index("ix_appointment_reminders_status", "status"),
        Index("ix_appointment_reminders_moment", "moment_at"),
        Index("ix_appointment_reminders_reply", "reply"),
    )

    id: Mapped[uuid.UUID] = pk()
    quote_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("quotes.id", ondelete="CASCADE"), unique=True)
    status: Mapped[str] = mapped_column(String(12))
    skip_reason: Mapped[Optional[str]] = mapped_column(String(40))
    moment_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    transport: Mapped[Optional[str]] = mapped_column(String(20))
    reply: Mapped[Optional[str]] = mapped_column(String(20))
    replied_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


class InterestRegistration(Base):
    """'Coming soon' interest. Separate from leads: never routed, never counted as a booking."""
    __tablename__ = "interest_registrations"
    __table_args__ = (Index("ix_interest_city", "city_id"),)

    id: Mapped[uuid.UUID] = pk()
    city_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("cities.id", ondelete="CASCADE"))
    subarea_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("location_subareas.id", ondelete="SET NULL"))
    first_name: Mapped[Optional[str]] = mapped_column(String(80))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    phone: Mapped[Optional[str]] = mapped_column(String(32))
    consent_given: Mapped[bool] = mapped_column(Boolean)
    consent_text: Mapped[str] = mapped_column(Text)
    locale: Mapped[str] = mapped_column(String(10), default="en-CA", server_default="en-CA")
    attribution_raw: Mapped[dict] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class EmailSettings(Base, Timestamps):
    """The one row that turns "no mailbox configured" into a working desk, without a shell.

    Until now the transport was decided by environment variables alone, so changing who the desk
    writes to, or which mailbox it writes from, needed a redeploy and somebody with host access. This
    table is the same settings, owned from the admin area: one row, edited by an owner, read by
    `email_settings` and consulted by `notifications` before the environment.

    It is deliberately a single row rather than a key/value store: every field below is one the wire
    needs, and a schema that can hold anything is a schema nobody can review. `transport` is `auto` by
    default, which means "use the environment, as before" - so an untouched deployment behaves exactly
    as it did on the day before this table existed.

    The SMTP password is stored here because the product has to authenticate as itself between
    requests; it is never returned by the API (see `email_settings.serialize`), and an empty write
    means "leave it alone" rather than "erase it".
    """

    __tablename__ = "email_settings"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_email_settings_single_row"),
        CheckConstraint(_in("transport", ("auto", "smtp", "resend", "postmark", "console", "none")),
                        name="ck_email_settings_transport"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    transport: Mapped[str] = mapped_column(String(12), default="auto", server_default="auto")
    smtp_host: Mapped[Optional[str]] = mapped_column(String(200))
    smtp_port: Mapped[Optional[int]] = mapped_column(Integer)
    smtp_user: Mapped[Optional[str]] = mapped_column(String(200))
    smtp_password: Mapped[Optional[str]] = mapped_column(Text)
    smtp_use_tls: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    email_from: Mapped[Optional[str]] = mapped_column(String(200))
    email_reply_to: Mapped[Optional[str]] = mapped_column(String(200))
    desk_email: Mapped[Optional[str]] = mapped_column(String(200))
    public_app_url: Mapped[Optional[str]] = mapped_column(String(200))
    updated_by: Mapped[Optional[str]] = mapped_column(String(120))
    last_tested_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_test_ok: Mapped[Optional[bool]] = mapped_column(Boolean)
    last_test_error: Mapped[Optional[str]] = mapped_column(String(200))


class ShopApplication(Base, Timestamps):
    """A shop that asked to join Tires4Today directly from `/for-shops` (any geography).

    Unlike `Prospect`, `city_id` is nullable so independent shops outside the currently seeded
    cities can still apply and enter the operator's queue without being dropped.
    """
    __tablename__ = "shop_applications"
    __table_args__ = (
        CheckConstraint(_in("status", SHOP_APPLICATION_STATUSES), name="ck_shop_applications_status"),
        CheckConstraint("install_capacity_per_day IS NULL OR install_capacity_per_day >= 0",
                        name="ck_shop_applications_capacity"),
        Index("ix_shop_applications_status_created", "status", "created_at"),
    )

    id: Mapped[uuid.UUID] = pk()
    city_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("cities.id", ondelete="SET NULL"))
    business_name: Mapped[str] = mapped_column(String(200))
    contact_name: Mapped[Optional[str]] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(200))
    phone: Mapped[Optional[str]] = mapped_column(String(32))
    address: Mapped[Optional[str]] = mapped_column(String(240))
    city_name: Mapped[str] = mapped_column(String(120))
    region: Mapped[Optional[str]] = mapped_column(String(80))
    sells_used_tires: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    install_capacity_per_day: Mapped[Optional[int]] = mapped_column(Integer)
    sample_inventory: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="pending", server_default="pending")
    converted_shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shops.id", ondelete="SET NULL"))
    notes: Mapped[Optional[str]] = mapped_column(Text)


VEHICLE_CLASSES = ("compact_sedan", "suv_crossover", "light_truck_van", "ev_hybrid", "unknown")
VEHICLE_AGE_BANDS = ("0_3_yrs", "4_8_yrs", "9_plus_yrs", "unknown")


class EmailSubscription(Base, Timestamps):
    """One CASL-auditable email profile per normalized email address.

    Never auto-opts a driver in from transactional `leads.consent_given`. `opted_in` is True only
    when the driver explicitly checks the separate unchecked marketing checkbox.
    """
    __tablename__ = "email_subscriptions"
    __table_args__ = (
        Index("ix_email_subscriptions_city_optin", "city_id", "opted_in"),
        Index("ix_email_subscriptions_fsa", "postal_fsa"),
    )

    id: Mapped[uuid.UUID] = pk()
    email: Mapped[str] = mapped_column(String(200), unique=True)
    first_name: Mapped[Optional[str]] = mapped_column(String(80))
    city_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("cities.id", ondelete="SET NULL"))
    postal_fsa: Mapped[Optional[str]] = mapped_column(String(6))
    opted_in: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    consent_text: Mapped[Optional[str]] = mapped_column(Text)
    consent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    consent_source: Mapped[Optional[str]] = mapped_column(String(40))
    unsubscribe_token: Mapped[str] = mapped_column(String(64), unique=True)
    unsubscribed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_emailed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_campaign_key: Mapped[Optional[str]] = mapped_column(String(160))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))

    vehicles: Mapped[list["DriverVehicle"]] = relationship(
        back_populates="subscription", cascade="all, delete-orphan"
    )


class DriverVehicle(Base, Timestamps):
    """Household garage row linked to an email profile (supports 2+ cars per household)."""
    __tablename__ = "driver_vehicles"
    __table_args__ = (
        CheckConstraint(_in("vehicle_class", VEHICLE_CLASSES), name="ck_driver_vehicles_class"),
        CheckConstraint(_in("vehicle_age_band", VEHICLE_AGE_BANDS), name="ck_driver_vehicles_age_band"),
        Index("ix_driver_vehicles_sub", "subscription_id"),
        Index("ix_driver_vehicles_size", "tire_size_normalized"),
        Index("ix_driver_vehicles_class", "vehicle_class"),
    )

    id: Mapped[uuid.UUID] = pk()
    subscription_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("email_subscriptions.id", ondelete="CASCADE")
    )
    lead_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"))
    year: Mapped[Optional[int]] = mapped_column(Integer)
    make: Mapped[Optional[str]] = mapped_column(String(80))
    model: Mapped[Optional[str]] = mapped_column(String(80))
    trim: Mapped[Optional[str]] = mapped_column(String(120))
    tire_size_normalized: Mapped[Optional[str]] = mapped_column(String(20))
    rim_size: Mapped[Optional[int]] = mapped_column(Integer)
    vehicle_class: Mapped[str] = mapped_column(String(30), default="unknown", server_default="unknown")
    vehicle_age_band: Mapped[str] = mapped_column(String(20), default="unknown", server_default="unknown")
    tire_type: Mapped[Optional[str]] = mapped_column(String(20))
    wants_used: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    last_need_type: Mapped[Optional[str]] = mapped_column(String(20))
    priority: Mapped[Optional[str]] = mapped_column(String(30))
    budget: Mapped[Optional[str]] = mapped_column(String(20))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))

    subscription: Mapped[EmailSubscription] = relationship(back_populates="vehicles")


class AudienceCampaignSend(Base):
    """Append-only send & cooldown log for Rack Drop alerts and targeted sponsor digests."""
    __tablename__ = "audience_campaign_sends"
    __table_args__ = (
        Index("ix_audience_campaign_sends_sub_sent", "subscription_id", "sent_at"),
        Index("ix_audience_campaign_sends_shop", "shop_id"),
    )

    id: Mapped[uuid.UUID] = pk()
    kind: Mapped[str] = mapped_column(String(40))
    city_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("cities.id", ondelete="SET NULL"))
    shop_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("shops.id", ondelete="SET NULL"))
    subscription_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("email_subscriptions.id", ondelete="CASCADE")
    )
    segment_key: Mapped[Optional[str]] = mapped_column(String(160))
    subject: Mapped[str] = mapped_column(String(300))
    status: Mapped[str] = mapped_column(String(16))
    dedupe_key: Mapped[Optional[str]] = mapped_column(String(200), unique=True)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict, server_default=text("'{}'::jsonb"))
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

# --------------------------------------------------------------------------- loyalty
#
# The first thing in this schema that is a *client* rather than a request: a person who belongs to a shop
# and comes back. The reasoning for each column lives in `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md`
# section 3, and the four tables arrive together in migration `0033` because none of them stands alone.
#
# Two house rules show up in every one of these tables. There is no free-text name anywhere, because a
# name with no email and no phone is personal data that `privacy._identifiers` cannot find, which would
# make the Privacy page's deletion promise false for exactly the people this feature creates. And every
# table carries `is_demo`, defaulted from the shop, so a card issued at a demo shop can never become a
# real liability figure.


class LoyaltyMember(Base, Timestamps):
    """One person's membership at one shop: a permanent tap token, and an optional email or phone.

    The token is stored as a SHA-256 and never in clear, for the reason `access_links` gives: a leaked
    copy of this table must not let anyone mint referral codes as somebody else, and those codes spend
    our fee. The clear token exists only in the wallet URL the member keeps.

    `external_ref` is the shop's own identifier for this customer, nullable because almost nobody has
    one. It exists so a shop importing its punch-card list is idempotent: without it a second import
    duplicates every member, and there is no way to tell the two runs apart.
    """

    __tablename__ = "loyalty_members"
    __table_args__ = (
        Index("ix_loyalty_members_token_hash", "token_hash", unique=True),
        # Partial, because most members enrol by tapping and carry no reference at all.
        Index("uq_loyalty_members_shop_external_ref", "shop_id", "external_ref", unique=True,
              postgresql_where=text("external_ref IS NOT NULL")),
        Index("ix_loyalty_members_shop", "shop_id"),
        # Section 3.11 resolves a member by contact, so both are indexed. The stored values are already
        # normalised by the one normaliser the erase path uses.
        Index("ix_loyalty_members_email", "email"),
        Index("ix_loyalty_members_phone", "phone"),
    )

    id: Mapped[uuid.UUID] = pk()
    shop_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("shops.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64))
    email: Mapped[Optional[str]] = mapped_column(String(200))
    phone: Mapped[Optional[str]] = mapped_column(String(20))
    external_ref: Mapped[Optional[str]] = mapped_column(String(100))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class LoyaltyCode(Base, Timestamps):
    """One short shareable code for one member and one price week.

    There is no expiry column, and that is the design rather than an omission. A code's permission is one
    clock, the price's truth is another: the code is good for the week starting `window_start`, and the
    price behind it is good only while `sellable_gates` says so. A second expiry here would be a rival
    source of truth for freshness, and the two would eventually disagree.

    Uniqueness on `lower(code)` is created by migration `0033` as an expression index, which a column
    declaration cannot express. It matters because a code gets read aloud and typed by a friend, so case
    must never be the difference between two live codes.
    """

    __tablename__ = "loyalty_codes"
    __table_args__ = (
        # One code per member per price week: issuing this week's code twice is a no-op, not a second code.
        Index("uq_loyalty_codes_member_window", "member_id", "window_start", unique=True),
        Index("ix_loyalty_codes_member", "member_id"),
    )

    id: Mapped[uuid.UUID] = pk()
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loyalty_members.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(16))
    window_start: Mapped[date] = mapped_column(Date)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class LoyaltyReferral(Base, Timestamps):
    """A code use, and later the lead it produced. Link, never merge.

    `tap_nonce` is the one-time form nonce behind a server-rendered tap, and NULL for a referral that
    arrived from a point of sale, an API client or an import, where there is no form to double-submit. The
    unique `(code_id, tap_nonce)` pair is what makes a double-submitted tap a no-op rather than a second
    referral. `lead_id` is unique so two codes cannot both claim the same install.

    `match_basis` records *which field* resolved a cross-reference, "email" or "phone", and never its
    value. The value already lives on the lead this row points at, so copying it here would give erasure a
    second place to reach for no audit benefit. NULL means no cross-reference was attempted, as on a plain
    code tap.
    """

    __tablename__ = "loyalty_referrals"
    __table_args__ = (
        Index("uq_loyalty_referrals_code_nonce", "code_id", "tap_nonce", unique=True),
        Index("uq_loyalty_referrals_lead", "lead_id", unique=True,
              postgresql_where=text("lead_id IS NOT NULL")),
        Index("ix_loyalty_referrals_code", "code_id"),
        CheckConstraint(_in("source", REFERRAL_SOURCES), name="ck_loyalty_referrals_source"),
        CheckConstraint(_in("match_basis", MATCH_BASES), name="ck_loyalty_referrals_match_basis"),
    )

    id: Mapped[uuid.UUID] = pk()
    code_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loyalty_codes.id", ondelete="CASCADE"))
    tap_nonce: Mapped[Optional[str]] = mapped_column(String(64))
    lead_id: Mapped[Optional[uuid.UUID]] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"))
    source: Mapped[str] = mapped_column(String(10), default="tap", server_default="tap")
    match_basis: Mapped[Optional[str]] = mapped_column(String(20))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class LoyaltyEvent(Base):
    """One append-only fact about a member or a reward. The ledger.

    Append-only means there is a `created_at` and deliberately no `updated_at`: a row that can be edited is
    not a ledger. A correction arrives as a `reward_adjusted` event, which is why that event type exists.

    `event_type` and `actor` are closed sets enforced by the database, so the vocabulary cannot drift into
    free text. `amount_cents` is only ever set by a reward event and only ever the discount we actually
    gave up out of our own fee; there is no column for a balance because the plan has no balance to hold.

    The unique `(install_id, event_type)` pair is the idempotency key for the money: a retried visit
    cannot credit the same install twice, because the second insert is refused by the database rather than
    by a check in Python.
    """

    __tablename__ = "loyalty_events"
    __table_args__ = (
        Index("uq_loyalty_events_install_type", "install_id", "event_type", unique=True,
              postgresql_where=text("install_id IS NOT NULL")),
        Index("ix_loyalty_events_member_created", "member_id", "created_at"),
        Index("ix_loyalty_events_type_created", "event_type", "created_at"),
        CheckConstraint(_in("event_type", LOYALTY_EVENT_TYPES), name="ck_loyalty_events_event_type"),
        CheckConstraint(_in("actor", LOYALTY_ACTORS), name="ck_loyalty_events_actor"),
        CheckConstraint("amount_cents IS NULL OR amount_cents >= 0",
                        name="ck_loyalty_events_amount"),
    )

    id: Mapped[uuid.UUID] = pk()
    # Cascades with the member, unlike every other row here: the ledger keeps its anonymised counts, but a
    # member row that no longer exists cannot own events. Erasure clears contacts and writes one event, it
    # does not drop the member - see section 6, decision D5.
    member_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("loyalty_members.id", ondelete="CASCADE"))
    event_type: Mapped[str] = mapped_column(String(30))
    actor: Mapped[str] = mapped_column(String(10))
    referral_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("loyalty_referrals.id", ondelete="SET NULL"))
    install_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("installs.id", ondelete="SET NULL"))
    amount_cents: Mapped[Optional[int]] = mapped_column(Integer)
    detail: Mapped[Optional[str]] = mapped_column(String(200))
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class SchedulerRun(Base):
    """One row per call an unattended scheduler credential made.

    This exists because the most important clock in the system could not be observed. The chase on the
    desk, the day-before reminder and the email-outbox drain are all started by an outside scheduler,
    and until now nothing wrote down that a scheduled call had happened - so "the clocks ran often
    enough" was a fact only a person could obtain, by reading run history by hand (AG-0351). A clock
    nobody can see is not a guarantee, it is a hope.

    Three deliberate choices:

    - **Recorded at authentication, not in each run.** One row says the scheduler woke up, whichever
      route it called. A per-route record would let one working clock cover for a dead one.
    - **No outcome column.** Whether the run sent anything is answerable from what it wrote; a row here
      answers only "did the clock tick", which is the question nothing else could answer.
    - **Pruned on write, not on a clock.** The row is only useful for the window the readout asks
      about, so older rows are deleted as new ones arrive. A retention job would need the very clock
      this table exists to watch.
    """

    __tablename__ = "scheduler_runs"
    __table_args__ = (
        Index("ix_scheduler_runs_ran_at", "ran_at"),
        Index("ix_scheduler_runs_path_ran_at", "path", "ran_at"),
    )

    id: Mapped[uuid.UUID] = pk()
    # The scheduler route that was called, so a clock that only ever polls status is visible as that.
    path: Mapped[str] = mapped_column(String(120))
    # The account name, kept for attribution and never the token: a run must not be a way to leak one.
    account: Mapped[Optional[str]] = mapped_column(String(120))
    ran_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
