from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, PlainSerializer

Num = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]

Setting = Literal["lake_mountain", "beach_coastal", "urban_hybrid"]
Focus = Literal["cash_flow", "tax_savings", "appreciation", "lifestyle"]
Reaction = Literal["up", "down"]


class Market(BaseModel):
    id: str
    name: str
    state: str
    towns: list[str]
    setting: Setting
    typical_traveler: str
    annual_appreciation: Num
    land_value_pct: Num


class SetupItem(BaseModel):
    item: str
    cost: Num


class Tiers(BaseModel):
    low: Num
    mid: Num
    high: Num


class Comp(BaseModel):
    listing_id: str
    revenue: Num
    bedrooms: int
    sleeps: int


class Deal(BaseModel):
    id: str
    address: str
    city: str
    state: str
    purchase_price: Num
    bedrooms: int | None
    baths: Num
    lot_acres: Num | None
    turnkey: bool
    interest_rate: Num
    closing_cost_pct: Num
    setup_items: list[SetupItem]
    annual_opex: Num
    revenue: Tiers
    est_year1_tax_savings: Num
    comps: list[Comp]
    highlights: list[str]
    analyst_notes: str
    approved_at: date
    market_id: str | None = None

    @property
    def setup_cost(self) -> Decimal:
        return sum((i.cost for i in self.setup_items), Decimal(0))


class Client(BaseModel):
    id: str
    name: str
    budget_range: str
    budget: Num
    budget_flexibility: Literal["flexible", "strict"]
    down_payment_pct: Num
    cohost_fee_pct: Num
    main_focus: Focus
    market_preferences: list[str]
    avoid_markets: list[str]
    setting_rank: dict[Setting, int]
    renovation_appetite: Literal["light", "medium", "heavy"]
    wow_factors: list[str]
    wants_turnkey: bool
    min_bedrooms: int
    notes: str
    onboarded_at: date
    preferred_market_ids: list[str] = []
    avoid_market_ids: list[str] = []


class Feedback(BaseModel):
    id: int | None = None
    client_id: str
    deal_id: str
    reaction: Reaction
    comment: str | None
    created_at: date


class CallSummary(BaseModel):
    id: int | None = None
    client_id: str
    call_date: date
    summary: str


class DataIssue(BaseModel):
    record_id: str
    field: str
    raw_value: str
    note: str


class FeedbackReason(BaseModel):
    model_config = ConfigDict(extra="forbid")

    deal_id: str
    reason: Literal["price", "location", "neighbors", "renovation", "layout", "vibe", "timing", "other"]
    counts_against_deal: bool


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signal: str
    quote: str
    source: Literal["call", "feedback", "notes"]
    date: date


class ClientSignals(BaseModel):
    model_config = ConfigDict(extra="forbid")

    preferred_settings: list[Setting]
    preferred_market_ids: list[str]
    avoided_market_ids: list[str]
    wants_waterfront: bool | None
    wants_newer_build: bool | None
    avoid_party_markets: bool | None
    max_cash: int | None
    deadline: date | None
    feedback_reasons: list[FeedbackReason]
    evidence: list[Evidence]


class SeedData(BaseModel):
    markets: list[Market]
    deals: list[Deal]
    clients: list[Client]
    feedback: list[Feedback]
    calls: list[CallSummary]
    issues: list[DataIssue]


class ScorePart(BaseModel):
    key: str
    points: float
    text: str


class Flag(BaseModel):
    kind: Literal["deadline", "inventory_gap", "conflict", "market_finder", "party_risk", "revenue_confidence"]
    level: Literal["info", "warn"]
    text: str
