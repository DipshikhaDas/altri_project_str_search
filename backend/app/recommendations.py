from datetime import date

from app.cleanup import resolve_market_names
from app.deal_math import DealNumbers, deal_breakdown, deal_numbers
from app.feedback import latest_reactions, sibling_note
from app.flags import client_flags, deal_flags
from app.models import Client, ClientSignals, Deal, Feedback, Focus, Market, Reaction
from app.ranking import headline, rank
from app.rules import Rule, broken_rules, near_miss, rule_reason
from app.schemas import ClientSummary, DealView, ExcludedDeal, FocusAngle, RankedDeal, Recommendations, RuleReason

TOP_MARKET_COUNT = 3
NO_PREFERENCE = "No preference"


def evaluate(client: Client, deals: list[Deal]) -> list[tuple[Deal, DealNumbers, list[Rule]]]:
    evaluated = []
    for deal in deals:
        numbers = deal_numbers(deal, client)
        evaluated.append((deal, numbers, broken_rules(deal, client, numbers)))
    return evaluated


def deal_notes(deal: Deal, deals: dict[str, Deal]) -> list[str]:
    notes = []
    sibling = sibling_note(deal, deals)
    if sibling is not None:
        notes.append(sibling)
    if deal.bedrooms is None:
        notes += [f"Bedrooms not in data. {h}" for h in deal.highlights if "bedroom" in h.lower()]
    return notes


def market_name(deal: Deal, markets: dict[str, Market]) -> str | None:
    market = markets.get(str(deal.market_id))
    return market.name if market else None


FOCUSES: tuple[Focus, ...] = ("cash_flow", "tax_savings", "appreciation", "lifestyle")


def focus_angles(client: Client, deal: Deal, market: Market | None, numbers: DealNumbers) -> list[FocusAngle]:
    return [
        FocusAngle(
            focus=focus,
            text=headline(client.model_copy(update={"main_focus": focus}), deal, market, numbers, show_rank=True),
            is_main=focus == client.main_focus,
        )
        for focus in FOCUSES
    ]


def deal_view(
    deal: Deal,
    numbers: DealNumbers,
    markets: dict[str, Market],
    deals: dict[str, Deal],
    last_reaction: Reaction | None,
) -> DealView:
    return DealView(
        deal_id=deal.id,
        address=deal.address,
        city=deal.city,
        state=deal.state,
        market_id=deal.market_id,
        market_name=market_name(deal, markets),
        purchase_price=deal.purchase_price,
        bedrooms=deal.bedrooms,
        turnkey=deal.turnkey,
        highlights=deal.highlights,
        numbers=numbers,
        last_reaction=last_reaction,
        notes=deal_notes(deal, deals),
    )


def recommend(
    client: Client,
    deals: list[Deal],
    markets: dict[str, Market],
    feedback: list[Feedback],
    signals: ClientSignals | None,
    today: date,
) -> Recommendations:
    own = [f for f in feedback if f.client_id == client.id]
    reactions = {deal_id: f.reaction for deal_id, f in latest_reactions(own).items()}
    by_id = {d.id: d for d in deals}
    evaluated = evaluate(client, deals)
    eligible = [(d, n) for d, n, rules in evaluated if not rules]
    scored = rank(client, eligible, markets, by_id, own, signals)
    numbers = {d.id: n for d, n in eligible}
    ranked = []
    for s in scored:
        deal = by_id[s.deal_id]
        view = deal_view(deal, numbers[deal.id], markets, by_id, reactions.get(deal.id))
        flags = deal_flags(deal, markets.get(str(deal.market_id)), signals)
        ranked.append(
            RankedDeal(
                **dict(view),
                breakdown=deal_breakdown(deal, client),
                angles=focus_angles(client, deal, markets.get(str(deal.market_id)), numbers[deal.id]),
                score=s.score,
                score_parts=s.parts,
                explanation=s.explanation,
                flags=flags,
            )
        )
    excluded = [
        ExcludedDeal(
            **dict(deal_view(d, n, markets, by_id, reactions.get(d.id))),
            rules=rules,
            reasons=[
                RuleReason(rule=r, text=rule_reason(r, d, client, n, market_name(d, markets))) for r in rules
            ],
            near_miss=near_miss(client, n, rules, reactions.get(d.id)),
        )
        for d, n, rules in sorted(evaluated, key=lambda e: e[0].id)
        if rules
    ]
    client_flag_list = client_flags(client, signals, [d for d, _ in eligible], markets, today)
    return Recommendations(client_id=client.id, ranked=ranked, excluded=excluded, client_flags=client_flag_list)


def preference_order(client: Client, markets: dict[str, Market]) -> list[str]:
    return ordered_market_ids(client.market_preferences, markets)


def ordered_market_ids(names: list[str], markets: dict[str, Market]) -> list[str]:
    """Market ids for the given names, in the order the client gave them, without repeats."""
    ordered: list[str] = []
    for name in names:
        for market_id in resolve_market_names([name], list(markets.values()))[0]:
            if market_id not in ordered:
                ordered.append(market_id)
    return ordered


def summarize(client: Client, markets: dict[str, Market], feedback_count: int) -> ClientSummary:
    names = [markets[m].name for m in preference_order(client, markets)[:TOP_MARKET_COUNT]]
    return ClientSummary(
        id=client.id,
        name=client.name,
        main_focus=client.main_focus,
        budget=client.budget,
        budget_flexibility=client.budget_flexibility,
        top_markets=names or [NO_PREFERENCE],
        feedback_count=feedback_count,
    )
