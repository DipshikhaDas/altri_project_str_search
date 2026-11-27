from decimal import Decimal

from app.deal_math import deal_breakdown, deal_numbers
from tests.factories import make_client, make_deal


def test_cash_needed_adds_down_payment_closing_and_setup_with_buffer() -> None:
    deal = make_deal(purchase_price=100_000, closing_cost_pct="0.03", setup=[6_000, 4_000])
    client = make_client(down_payment_pct="0.20")
    # 20,000 down + 3,000 closing + 11,000 setup (10,000 plus the 10% buffer)
    assert deal_numbers(deal, client).cash_needed == 34_000


def test_buffer_applies_to_setup_only() -> None:
    no_setup = make_deal(purchase_price=100_000, closing_cost_pct="0.03")
    assert deal_numbers(no_setup, make_client(down_payment_pct="0.20")).cash_needed == 23_000


def test_debt_service_is_yearly_payment_on_30_year_loan() -> None:
    # 125,000 price, 20% down: 100,000 loan at 6%. Mortgage tables: $599.55 a month.
    deal = make_deal(purchase_price=125_000, interest_rate="0.06")
    n = deal_numbers(deal, make_client(down_payment_pct="0.20"))
    assert round(n.debt_service / 12, 2) == Decimal("599.55")
    assert round(n.debt_service, 2) == Decimal("7194.61")


def test_all_cash_buyer_has_no_debt_service() -> None:
    assert deal_numbers(make_deal(), make_client(down_payment_pct=1)).debt_service == 0


def test_cash_flow_and_coc_for_each_revenue_tier() -> None:
    client = make_client(cohost_fee_pct="0.10")
    n = deal_numbers(make_deal(), client)
    # revenue - 20,000 opex - 10% co-host fee; cash needed 200,000
    assert (n.cash_flow.low, n.cash_flow.mid, n.cash_flow.high) == (Decimal(16_000), Decimal(25_000), Decimal(34_000))
    assert (n.coc.low, n.coc.mid, n.coc.high) == (Decimal("0.08"), Decimal("0.125"), Decimal("0.17"))


def test_debt_service_comes_out_of_cash_flow() -> None:
    deal = make_deal(purchase_price=125_000, interest_rate="0.06")
    n = deal_numbers(deal, make_client(down_payment_pct="0.20"))
    # 40,000 - 20,000 opex - 7,194.61 debt service
    assert round(n.cash_flow.low, 2) == Decimal("12805.39")


def test_cash_flow_can_be_negative() -> None:
    n = deal_numbers(make_deal(annual_opex=45_000), make_client())
    assert n.cash_flow.low == -5_000
    assert n.coc.low < 0


def test_same_deal_looks_different_to_different_clients() -> None:
    deal = make_deal(purchase_price=100_000)
    small_down = deal_numbers(deal, make_client(down_payment_pct="0.20", cohost_fee_pct="0.20"))
    all_cash = deal_numbers(deal, make_client(down_payment_pct=1))
    assert small_down.cash_needed == 20_000
    assert all_cash.cash_needed == 100_000
    assert small_down.cash_flow.low < all_cash.cash_flow.low


def test_breakdown_shows_each_part() -> None:
    deal = make_deal(purchase_price=100_000, closing_cost_pct="0.03", setup=[6_000, 4_000])
    b = deal_breakdown(deal, make_client(down_payment_pct="0.20", cohost_fee_pct="0.10"))
    assert (b.down_payment, b.closing_costs, b.setup_cost, b.setup_with_buffer) == tuple(map(Decimal, (20_000, 3_000, 10_000, 11_000)))
    assert b.loan_amount == 80_000
    assert (b.cohost_fee.low, b.cohost_fee.mid, b.cohost_fee.high) == tuple(map(Decimal, (4_000, 5_000, 6_000)))


def test_breakdown_adds_up_to_the_numbers() -> None:
    deal = make_deal(purchase_price=420_000, closing_cost_pct="0.03", setup=[55_000], interest_rate="0.07")
    client = make_client(down_payment_pct="0.20", cohost_fee_pct="0.12")
    b, n = deal_breakdown(deal, client), deal_numbers(deal, client)
    assert b.down_payment + b.closing_costs + b.setup_with_buffer == n.cash_needed
    assert b.debt_service == n.debt_service
    assert b.revenue.mid - b.opex - b.cohost_fee.mid - b.debt_service == n.cash_flow.mid
