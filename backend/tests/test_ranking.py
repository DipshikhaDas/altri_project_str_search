from typing import Any

import pytest

from app.deal_math import deal_numbers
from app.models import Client, ClientSignals, Deal, Market, ScorePart
from app.ranking import ScoredDeal, explanation, headline, rank
from app.recommendations import focus_angles
from app.weights import WEIGHTS
from tests.factories import make_client, make_deal, make_market

LAKE = make_market(id="M-LAKE", name="Lakeside", setting="lake_mountain", annual_appreciation="0.02")
BEACH = make_market(id="M-BEACH", name="Seaside", setting="beach_coastal", annual_appreciation="0.05")
CITY = make_market(id="M-CITY", name="Downtown", setting="urban_hybrid", annual_appreciation="0.03")
MARKETS = {m.id: m for m in (LAKE, BEACH, CITY)}


def ranked(client: Client, *deals: Deal, signals: ClientSignals | None = None) -> list[ScoredDeal]:
    eligible = [(d, deal_numbers(d, client)) for d in deals]
    return rank(client, eligible, MARKETS, {d.id: d for d in deals}, [], signals)


def focus_points(client: Client, *deals: Deal) -> dict[str, float]:
    return {s.deal_id: s.parts[0].points for s in ranked(client, *deals)}


def order(client: Client, *deals: Deal) -> list[str]:
    return [s.deal_id for s in ranked(client, *deals)]


# All deals below are all-cash at $200,000, so CoC on low revenue = (low revenue - 20,000) / 200,000.


def test_cash_flow_client_ranks_by_coc() -> None:
    five = make_deal(id="D-5", revenue=(30_000, 50_000, 60_000), market_id="M-LAKE")  # CoC 5%
    ten = make_deal(id="D-10", revenue=(40_000, 50_000, 60_000), market_id="M-LAKE")  # CoC 10%
    fifteen = make_deal(id="D-15", revenue=(50_000, 50_000, 60_000), market_id="M-LAKE")  # CoC 15%
    assert order(make_client(main_focus="cash_flow"), five, fifteen, ten) == ["D-15", "D-10", "D-5"]


def test_tax_client_ranks_by_tax_savings_over_cash() -> None:
    small = make_deal(id="D-S", est_year1_tax_savings=10_000, market_id="M-LAKE")
    big = make_deal(id="D-B", est_year1_tax_savings=40_000, market_id="M-LAKE")
    assert order(make_client(main_focus="tax_savings"), small, big) == ["D-B", "D-S"]


def test_appreciation_client_ranks_by_market_growth() -> None:
    lake = make_deal(id="D-L", market_id="M-LAKE")  # 2% growth
    beach = make_deal(id="D-B", market_id="M-BEACH")  # 5% growth
    client = make_client(main_focus="appreciation", setting_rank={"lake_mountain": 1, "beach_coastal": 2, "urban_hybrid": 3})
    assert order(client, lake, beach) == ["D-B", "D-L"]


def test_lifestyle_client_ranks_top_setting_over_more_cash_flow() -> None:
    city = make_deal(id="D-CITY", revenue=(80_000, 90_000, 100_000), market_id="M-CITY")
    beach = make_deal(id="D-BEACH", revenue=(25_000, 30_000, 35_000), market_id="M-BEACH")
    client = make_client(main_focus="lifestyle", setting_rank={"beach_coastal": 1, "lake_mountain": 2, "urban_hybrid": 3})
    assert order(client, city, beach) == ["D-BEACH", "D-CITY"]


def test_same_deals_rank_differently_by_main_focus() -> None:
    cash_cow = make_deal(id="D-CASH", revenue=(60_000, 60_000, 60_000), est_year1_tax_savings=5_000, market_id="M-LAKE")
    tax_play = make_deal(id="D-TAX", revenue=(30_000, 30_000, 30_000), est_year1_tax_savings=50_000, market_id="M-LAKE")
    assert order(make_client(main_focus="cash_flow"), cash_cow, tax_play) == ["D-CASH", "D-TAX"]
    assert order(make_client(main_focus="tax_savings"), cash_cow, tax_play) == ["D-TAX", "D-CASH"]


def test_best_deal_gets_full_focus_points_and_worst_gets_none() -> None:
    low = make_deal(id="D-LOW", revenue=(30_000, 50_000, 60_000), market_id="M-LAKE")
    high = make_deal(id="D-HIGH", revenue=(50_000, 50_000, 60_000), market_id="M-LAKE")
    focus = {s.deal_id: s.parts[0].points for s in ranked(make_client(), low, high)}
    assert focus == {"D-HIGH": WEIGHTS["focus"], "D-LOW": 0.0}


def test_cash_flow_focus_points_follow_the_size_of_the_coc_gap() -> None:
    five = make_deal(id="D-5", revenue=(30_000, 50_000, 60_000), market_id="M-LAKE")  # CoC 5%
    six = make_deal(id="D-6", revenue=(32_000, 50_000, 60_000), market_id="M-LAKE")  # CoC 6%
    fifteen = make_deal(id="D-15", revenue=(50_000, 50_000, 60_000), market_id="M-LAKE")  # CoC 15%
    points = focus_points(make_client(main_focus="cash_flow"), five, six, fifteen)
    assert points == pytest.approx({"D-5": 0.0, "D-6": WEIGHTS["focus"] * 0.1, "D-15": WEIGHTS["focus"]})


def test_tax_focus_points_follow_the_size_of_the_savings_gap() -> None:
    deals = [make_deal(id=f"D-{k}", est_year1_tax_savings=k * 1_000, market_id="M-LAKE") for k in (10, 20, 50)]
    points = focus_points(make_client(main_focus="tax_savings"), *deals)
    assert points == pytest.approx({"D-10": 0.0, "D-20": WEIGHTS["focus"] * 0.25, "D-50": WEIGHTS["focus"]})


def test_appreciation_focus_points_follow_the_size_of_the_growth_gap() -> None:
    lake, city, beach = (make_deal(id=f"D-{m.id}", market_id=m.id) for m in (LAKE, CITY, BEACH))  # 2%, 3%, 5%
    points = focus_points(make_client(main_focus="appreciation"), lake, city, beach)
    assert points == pytest.approx({"D-M-LAKE": 0.0, "D-M-CITY": WEIGHTS["focus"] / 3, "D-M-BEACH": WEIGHTS["focus"]})


def test_lifestyle_focus_points_break_setting_ties_by_cash_flow_rank() -> None:
    deals = [make_deal(id=f"D-{k}", revenue=(k * 1_000, 50_000, 60_000), market_id="M-LAKE") for k in (21, 22, 90)]
    points = focus_points(make_client(main_focus="lifestyle"), *deals)
    assert points == pytest.approx({"D-21": 0.0, "D-22": WEIGHTS["focus"] / 2, "D-90": WEIGHTS["focus"]})


def test_equal_deals_all_get_full_focus_points() -> None:
    a, b = make_deal(id="D-A", market_id="M-LAKE"), make_deal(id="D-B", market_id="M-LAKE")
    assert focus_points(make_client(), a, b) == {"D-A": WEIGHTS["focus"], "D-B": WEIGHTS["focus"]}


def test_market_the_client_asked_for_beats_an_onboarding_preferred_market() -> None:
    onboarding, asked = make_deal(id="D-A", market_id="M-CITY"), make_deal(id="D-B", market_id="M-BEACH")
    client = make_client(
        preferred_market_ids=["M-CITY"],
        setting_rank={"lake_mountain": 1, "urban_hybrid": 2, "beach_coastal": 3},
    )
    signals = ClientSignals(
        preferred_settings=[], preferred_market_ids=["M-BEACH"], avoided_market_ids=[],
        wants_waterfront=None, wants_newer_build=None, avoid_party_markets=None,
        max_cash=None, deadline=None, feedback_reasons=[], evidence=[],
    )
    # Both CoC 10%. City: preferred market + second setting. Beach: the market from the client's comment.
    assert [s.deal_id for s in ranked(client, onboarding, asked, signals=signals)] == ["D-B", "D-A"]


def test_ties_break_by_deal_id() -> None:
    a, b = make_deal(id="D-A", market_id="M-LAKE"), make_deal(id="D-B", market_id="M-LAKE")
    assert order(make_client(), b, a) == ["D-A", "D-B"]


def test_preferred_market_lifts_an_equal_deal() -> None:
    lake, city = make_deal(id="D-A", market_id="M-LAKE"), make_deal(id="D-B", market_id="M-CITY")
    client = make_client(
        preferred_market_ids=["M-CITY"],
        setting_rank={"lake_mountain": 1, "urban_hybrid": 2, "beach_coastal": 3},
    )
    # Both CoC 10%; lake gets the top-setting bonus (6), city gets preferred market (8) + second setting (3).
    assert order(client, lake, city) == ["D-B", "D-A"]


def test_ranked_deal_explanation() -> None:
    client = make_client(preferred_market_ids=["M-LAKE"])
    [scored] = ranked(client, make_deal(market_id="M-LAKE"))
    assert scored.explanation == (
        "CoC 10.0% on low revenue. In Lakeside, a preferred market. Lake & mountain, the client's top setting."
    )


def test_explanation_keeps_the_two_biggest_reasons() -> None:
    parts = [
        ScorePart(key="focus", points=50, text="Ignored focus text."),
        ScorePart(key="wow", points=4, text="Has the views you asked for."),
        ScorePart(key="turnkey_miss", points=-6, text="Not turnkey, and the client wants turnkey."),
        ScorePart(key="setting_rank_2", points=3, text="Second-choice setting."),
    ]
    assert explanation("CoC 5.0% on low revenue", parts) == (
        "CoC 5.0% on low revenue. Not turnkey, and the client wants turnkey. Has the views you asked for."
    )


def headline_for(focus: str, market: Market = LAKE, **deal: Any) -> str:
    client, d = make_client(main_focus=focus), make_deal(market_id=market.id, **deal)
    return headline(client, d, market, deal_numbers(d, client))


def test_headline_for_each_focus() -> None:
    assert headline_for("cash_flow") == "CoC 10.0% on low revenue"
    assert headline_for("tax_savings", est_year1_tax_savings=30_000) == "Tax savings $30.0K, 15.0% of cash"
    assert headline_for("appreciation", BEACH) == "Equity growth 5.0% of cash per year"
    assert headline_for("lifestyle") == "Lake & mountain, cash flow $20.0K on low revenue"


def test_focus_angles_show_every_focus_and_mark_the_main_one() -> None:
    client = make_client(main_focus="tax_savings")
    d = make_deal(market_id=BEACH.id, est_year1_tax_savings=30_000)
    angles = focus_angles(client, d, BEACH, deal_numbers(d, client))
    assert [(a.focus, a.text, a.is_main) for a in angles] == [
        ("cash_flow", "CoC 10.0% on low revenue", False),
        ("tax_savings", "Tax savings $30.0K, 15.0% of cash", True),
        ("appreciation", "Equity growth 5.0% of cash per year", False),
        ("lifestyle", "Beach & coastal (client's #2), cash flow $20.0K on low revenue", False),
    ]


def test_lifestyle_angle_shows_where_the_setting_ranks_for_the_client() -> None:
    client = make_client(setting_rank={"urban_hybrid": 1, "beach_coastal": 2, "lake_mountain": 3})
    texts = {
        m.id: focus_angles(client, d, m, deal_numbers(d, client))[3].text
        for m in (CITY, BEACH, LAKE)
        for d in [make_deal(market_id=m.id)]
    }
    assert texts == {
        "M-CITY": "Urban hybrid (client's #1), cash flow $20.0K on low revenue",
        "M-BEACH": "Beach & coastal (client's #2), cash flow $20.0K on low revenue",
        "M-LAKE": "Lake & mountain (client's #3), cash flow $20.0K on low revenue",
    }
