from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from app.deal_math import DealNumbers
from app.models import Client, Deal, Reaction

Rule = Literal["over_budget", "avoided_market", "too_few_bedrooms", "bedrooms_unknown", "does_not_pencil"]

FLEXIBLE_FACTOR = Decimal("1.10")
MIN_COC = Decimal("0.03")
NEAR_MISS_BUDGET_FACTOR = Decimal("1.05")
NEAR_MISS_COC_FLOOR = Decimal("0.02")


def budget_limit(client: Client) -> Decimal:
    if client.budget_flexibility == "flexible":
        return client.budget * FLEXIBLE_FACTOR
    return client.budget


def does_not_pencil(client: Client, numbers: DealNumbers) -> bool:
    if client.main_focus == "lifestyle":
        return numbers.cash_flow.low < 0
    return numbers.coc.low < MIN_COC


def broken_rules(deal: Deal, client: Client, numbers: DealNumbers) -> list[Rule]:
    rules: list[Rule] = []
    if numbers.cash_needed > budget_limit(client):
        rules.append("over_budget")
    if deal.market_id in client.avoid_market_ids:
        rules.append("avoided_market")
    if deal.bedrooms is not None and deal.bedrooms < client.min_bedrooms:
        rules.append("too_few_bedrooms")
    if deal.bedrooms is None:
        rules.append("bedrooms_unknown")
    if does_not_pencil(client, numbers):
        rules.append("does_not_pencil")
    return rules


def thousands(amount: Decimal) -> str:
    return f"${(amount / 1000).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}K"


def percent(rate: Decimal) -> str:
    return f"{(rate * 100).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)}%"


def signed_thousands(amount: Decimal) -> str:
    return f"-{thousands(-amount)}" if amount < 0 else thousands(amount)


def rule_reason(rule: Rule, deal: Deal, client: Client, numbers: DealNumbers, market_name: str | None) -> str:
    if rule == "over_budget":
        limit = budget_limit(client)
        flex = " (budget + 10%)" if client.budget_flexibility == "flexible" else ""
        over = thousands(numbers.cash_needed - limit)
        return f"Cash needed {thousands(numbers.cash_needed)}, limit {thousands(limit)}{flex}: {over} over"
    if rule == "avoided_market":
        return f"In {market_name or deal.market_id}, a market the client avoids"
    if rule == "too_few_bedrooms":
        return f"{deal.bedrooms} bedrooms, client needs {client.min_bedrooms}"
    if rule == "bedrooms_unknown":
        return f"Bedroom count not in the data, client needs {client.min_bedrooms}"
    if client.main_focus == "lifestyle":
        return f"Cash flow on low revenue {signed_thousands(numbers.cash_flow.low)}, needs $0 or more"
    return f"CoC on low revenue {percent(numbers.coc.low)}, needs {percent(MIN_COC)}"


def single_rule_gap(client: Client, numbers: DealNumbers, rule: Rule) -> str | None:
    if rule == "over_budget":
        limit = budget_limit(client)
        if numbers.cash_needed <= limit * NEAR_MISS_BUDGET_FACTOR:
            return f"{thousands(numbers.cash_needed - limit)} over the limit"
    if rule == "does_not_pencil" and client.main_focus != "lifestyle":
        if numbers.coc.low >= NEAR_MISS_COC_FLOOR:
            return f"CoC {percent(numbers.coc.low)}, needs {percent(MIN_COC)}"
    return None


def near_miss(
    client: Client, numbers: DealNumbers, rules: list[Rule], last_reaction: Reaction | None
) -> str | None:
    if len(rules) == 1:
        gap = single_rule_gap(client, numbers, rules[0])
        if gap:
            return gap
    if rules and last_reaction == "up":
        return "Client liked it"
    return None
