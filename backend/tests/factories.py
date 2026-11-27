from datetime import date
from decimal import Decimal

from app.models import Client, Deal, Market, SetupItem, Tiers


def make_market(**overrides: object) -> Market:
    values: dict[str, object] = {
        "id": "M-T1",
        "name": "Testville",
        "state": "PA",
        "towns": ["Testville"],
        "setting": "lake_mountain",
        "typical_traveler": "Families",
        "annual_appreciation": Decimal("0.03"),
        "land_value_pct": Decimal("0.20"),
    }
    return Market.model_validate(values | overrides)


def make_deal(
    *,
    revenue: tuple[int, int, int] = (40_000, 50_000, 60_000),
    setup: list[int] | None = None,
    **overrides: object,
) -> Deal:
    values: dict[str, object] = {
        "id": "D-T1",
        "address": "1 Test Rd",
        "city": "Testville",
        "state": "PA",
        "purchase_price": Decimal(200_000),
        "bedrooms": 4,
        "baths": Decimal(2),
        "lot_acres": None,
        "turnkey": True,
        "interest_rate": Decimal("0.06"),
        "closing_cost_pct": Decimal(0),
        "setup_items": [SetupItem(item=f"Item {i}", cost=Decimal(c)) for i, c in enumerate(setup or [])],
        "annual_opex": Decimal(20_000),
        "revenue": Tiers(low=Decimal(revenue[0]), mid=Decimal(revenue[1]), high=Decimal(revenue[2])),
        "est_year1_tax_savings": Decimal(0),
        "comps": [],
        "highlights": [],
        "analyst_notes": "",
        "approved_at": date(2026, 1, 1),
        "market_id": "M-T1",
    }
    return Deal.model_validate(values | overrides)


def make_client(**overrides: object) -> Client:
    values: dict[str, object] = {
        "id": "C-T1",
        "name": "Test Client",
        "budget_range": "",
        "budget": Decimal(1_000_000),
        "budget_flexibility": "strict",
        "down_payment_pct": Decimal(1),
        "cohost_fee_pct": Decimal(0),
        "main_focus": "cash_flow",
        "market_preferences": [],
        "avoid_markets": [],
        "setting_rank": {"lake_mountain": 1, "beach_coastal": 2, "urban_hybrid": 3},
        "renovation_appetite": "medium",
        "wow_factors": [],
        "wants_turnkey": False,
        "min_bedrooms": 1,
        "notes": "",
        "onboarded_at": date(2026, 1, 1),
    }
    return Client.model_validate(values | overrides)
