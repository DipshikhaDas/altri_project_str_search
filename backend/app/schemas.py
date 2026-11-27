from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.deal_math import DealBreakdown, DealNumbers
from app.models import CallSummary, Client, ClientSignals, Feedback, Flag, Focus, Num, Reaction, ScorePart, Setting
from app.rules import Rule


class MarketSuggestion(BaseModel):
    market_id: str
    name: str
    setting: Setting
    score: float
    eligible_count: int
    reasons: list[str]


class DealView(BaseModel):
    deal_id: str
    address: str
    city: str
    state: str
    market_id: str | None
    market_name: str | None
    purchase_price: Num
    bedrooms: int | None
    turnkey: bool
    highlights: list[str]
    numbers: DealNumbers
    last_reaction: Reaction | None
    notes: list[str]


class FocusAngle(BaseModel):

    focus: Focus
    text: str
    is_main: bool


class RankedDeal(DealView):
    breakdown: DealBreakdown
    angles: list[FocusAngle]
    score: float
    score_parts: list[ScorePart]
    explanation: str
    flags: list[Flag]


class RuleReason(BaseModel):
    rule: Rule
    text: str


class ExcludedDeal(DealView):
    rules: list[Rule]
    reasons: list[RuleReason]
    near_miss: str | None


class Recommendations(BaseModel):
    client_id: str
    ranked: list[RankedDeal]
    excluded: list[ExcludedDeal]
    client_flags: list[Flag]


class ClientSummary(BaseModel):
    id: str
    name: str
    main_focus: Focus
    budget: Num
    budget_flexibility: Literal["flexible", "strict"]
    top_markets: list[str]
    feedback_count: int


class ClientDetail(BaseModel):
    client: Client
    feedback: list[Feedback]
    calls: list[CallSummary]
    signals: ClientSignals | None
    budget_limit: Num
    preferred_markets: list[str]
    avoid_markets: list[str]
    unmatched_preferred: list[str]
    unmatched_avoid: list[str]


class FeedbackIn(BaseModel):
    client_id: str
    deal_id: str
    reaction: Reaction
    comment: str | None = Field(None, max_length=1000)

    @field_validator("comment")
    @classmethod
    def blank_comment_is_none(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return value
