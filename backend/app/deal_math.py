from decimal import Decimal

from pydantic import BaseModel

from app.models import Client, Deal, Num, Tiers

SETUP_CONTINGENCY = Decimal("1.10")
MONTHS = 12
TERM_MONTHS = 360  # 30 years


class DealNumbers(BaseModel):
    cash_needed: Num
    debt_service: Num
    cash_flow: Tiers
    coc: Tiers


def annual_debt_service(principal: Decimal, rate: Decimal) -> Decimal:
    monthly_rate = rate / MONTHS
    growth = (1 + monthly_rate) ** TERM_MONTHS
    payment = principal * monthly_rate * growth / (growth - 1)
    return payment * MONTHS


class DealBreakdown(BaseModel):

    down_payment_pct: Num
    down_payment: Num
    closing_cost_pct: Num
    closing_costs: Num
    setup_cost: Num
    setup_with_buffer: Num
    loan_amount: Num
    interest_rate: Num
    debt_service: Num
    revenue: Tiers
    opex: Num
    cohost_fee_pct: Num
    cohost_fee: Tiers


def deal_breakdown(deal: Deal, client: Client) -> DealBreakdown:
    price = deal.purchase_price
    loan = price * (1 - client.down_payment_pct)
    fee = client.cohost_fee_pct
    return DealBreakdown(
        down_payment_pct=client.down_payment_pct,
        down_payment=price * client.down_payment_pct,
        closing_cost_pct=deal.closing_cost_pct,
        closing_costs=price * deal.closing_cost_pct,
        setup_cost=deal.setup_cost,
        setup_with_buffer=deal.setup_cost * SETUP_CONTINGENCY,
        loan_amount=loan,
        interest_rate=deal.interest_rate,
        debt_service=annual_debt_service(loan, deal.interest_rate),
        revenue=deal.revenue,
        opex=deal.annual_opex,
        cohost_fee_pct=fee,
        cohost_fee=Tiers(low=deal.revenue.low * fee, mid=deal.revenue.mid * fee, high=deal.revenue.high * fee),
    )


def deal_numbers(deal: Deal, client: Client) -> DealNumbers:
    b = deal_breakdown(deal, client)
    cash_needed = b.down_payment + b.closing_costs + b.setup_with_buffer

    def cash_flow(revenue: Decimal, fee: Decimal) -> Decimal:
        return revenue - b.opex - fee - b.debt_service

    flow = Tiers(
        low=cash_flow(b.revenue.low, b.cohost_fee.low),
        mid=cash_flow(b.revenue.mid, b.cohost_fee.mid),
        high=cash_flow(b.revenue.high, b.cohost_fee.high),
    )
    coc = Tiers(
        low=flow.low / cash_needed,
        mid=flow.mid / cash_needed,
        high=flow.high / cash_needed,
    )
    return DealNumbers(
        cash_needed=cash_needed, debt_service=b.debt_service, cash_flow=flow, coc=coc
    )
