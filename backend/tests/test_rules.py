from decimal import Decimal

import pytest

from app.deal_math import deal_numbers
from app.models import Client, Deal
from app.rules import Rule, broken_rules, budget_limit, rule_reason
from tests.factories import make_client, make_deal


def rules(deal: Deal, client: Client) -> list[Rule]:
    return broken_rules(deal, client, deal_numbers(deal, client))


# The default deal: all cash, cash needed $200,000, CoC on low revenue 10%.


def test_good_deal_breaks_no_rules() -> None:
    assert rules(make_deal(), make_client()) == []


@pytest.mark.parametrize(
    ("budget", "flexibility", "limit"),
    [(200_000, "strict", 200_000), (200_000, "flexible", 220_000)],
)
def test_budget_limit(budget: int, flexibility: str, limit: int) -> None:
    assert budget_limit(make_client(budget=budget, budget_flexibility=flexibility)) == limit


@pytest.mark.parametrize(
    ("price", "budget", "flexibility", "expected"),
    [
        ("200000", 200_000, "strict", []),  # exactly at budget: allowed
        ("200000.01", 200_000, "strict", ["over_budget"]),  # one cent over
        ("210000", 200_000, "flexible", []),  # 5% over, flexible client
        ("220000", 200_000, "flexible", []),  # exactly 10% over: allowed
        ("220000.01", 200_000, "flexible", ["over_budget"]),  # past the 10%
        ("210000", 200_000, "strict", ["over_budget"]),  # strict client gets no stretch
    ],
)
def test_over_budget(price: str, budget: int, flexibility: str, expected: list[Rule]) -> None:
    client = make_client(budget=budget, budget_flexibility=flexibility)
    assert rules(make_deal(purchase_price=price), client) == expected


def test_avoided_market() -> None:
    client = make_client(avoid_market_ids=["M-T1"])
    assert rules(make_deal(market_id="M-T1"), client) == ["avoided_market"]
    assert rules(make_deal(market_id="M-T2"), client) == []


@pytest.mark.parametrize(
    ("bedrooms", "expected"),
    [(3, ["too_few_bedrooms"]), (4, []), (5, []), (None, ["bedrooms_unknown"])],
)
def test_bedrooms(bedrooms: int | None, expected: list[Rule]) -> None:
    assert rules(make_deal(bedrooms=bedrooms), make_client(min_bedrooms=4)) == expected


@pytest.mark.parametrize(
    ("low_revenue", "expected"),
    [
        (26_000, []),  # cash flow 6,000 / 200,000 = exactly 3%: pencils
        (25_999, ["does_not_pencil"]),  # 2.9995%: does not
        (20_000, ["does_not_pencil"]),  # 0%
    ],
)
def test_coc_must_be_at_least_3_percent(low_revenue: int, expected: list[Rule]) -> None:
    deal = make_deal(revenue=(low_revenue, 50_000, 60_000))
    assert rules(deal, make_client(main_focus="cash_flow")) == expected


def test_only_low_revenue_counts_for_pencil() -> None:
    deal = make_deal(revenue=(20_000, 100_000, 200_000))
    assert rules(deal, make_client()) == ["does_not_pencil"]


@pytest.mark.parametrize(
    ("low_revenue", "expected"),
    [
        (20_000, []),  # cash flow 0, CoC 0%: fine for lifestyle
        (22_000, []),  # CoC 1%: fine for lifestyle
        (19_999, ["does_not_pencil"]),  # cash flow -1
    ],
)
def test_lifestyle_only_needs_cash_flow_of_zero(low_revenue: int, expected: list[Rule]) -> None:
    deal = make_deal(revenue=(low_revenue, 50_000, 60_000))
    assert rules(deal, make_client(main_focus="lifestyle")) == expected


def test_same_low_coc_deal_fails_cash_flow_client_but_passes_lifestyle() -> None:
    deal = make_deal(revenue=(22_000, 50_000, 60_000))  # CoC 1%
    assert rules(deal, make_client(main_focus="cash_flow")) == ["does_not_pencil"]
    assert rules(deal, make_client(main_focus="tax_savings")) == ["does_not_pencil"]
    assert rules(deal, make_client(main_focus="lifestyle")) == []


def test_every_broken_rule_is_listed() -> None:
    client = make_client(budget=100_000, avoid_market_ids=["M-T1"], min_bedrooms=5)
    deal = make_deal(bedrooms=3, revenue=(20_000, 50_000, 60_000))
    assert rules(deal, client) == ["over_budget", "avoided_market", "too_few_bedrooms", "does_not_pencil"]


def test_flexible_limit_keeps_cents() -> None:
    assert budget_limit(make_client(budget="333333.33", budget_flexibility="flexible")) == Decimal("366666.663")


def reason(rule: Rule, deal: Deal, client: Client, market_name: str | None = "Testville") -> str:
    return rule_reason(rule, deal, client, deal_numbers(deal, client), market_name)


@pytest.mark.parametrize(
    ("flexibility", "expected"),
    [
        ("strict", "Cash needed $230.0K, limit $200.0K: $30.0K over"),
        ("flexible", "Cash needed $230.0K, limit $220.0K (budget + 10%): $10.0K over"),
    ],
)
def test_over_budget_reason(flexibility: str, expected: str) -> None:
    client = make_client(budget=200_000, budget_flexibility=flexibility)
    assert reason("over_budget", make_deal(purchase_price=230_000), client) == expected


def test_avoided_market_reason() -> None:
    assert reason("avoided_market", make_deal(), make_client()) == "In Testville, a market the client avoids"


def test_bedroom_reasons() -> None:
    client = make_client(min_bedrooms=4)
    assert reason("too_few_bedrooms", make_deal(bedrooms=3), client) == "3 bedrooms, client needs 4"
    assert reason("bedrooms_unknown", make_deal(bedrooms=None), client) == (
        "Bedroom count not in the data, client needs 4"
    )


def test_pencil_reason_shows_coc_for_investors() -> None:
    deal = make_deal(revenue=(25_000, 50_000, 60_000))  # CoC 2.5%
    assert reason("does_not_pencil", deal, make_client()) == "CoC on low revenue 2.5%, needs 3.0%"


def test_pencil_reason_shows_cash_flow_for_lifestyle() -> None:
    deal = make_deal(revenue=(17_900, 50_000, 60_000))  # cash flow -2,100
    assert reason("does_not_pencil", deal, make_client(main_focus="lifestyle")) == (
        "Cash flow on low revenue -$2.1K, needs $0 or more"
    )
