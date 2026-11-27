from app.models import ClientSignals, Deal, Feedback, Market, ScorePart
from app.weights import WEIGHTS

SIBLINGS = {"D-116": "D-126", "D-126": "D-116"}


def sibling_note(deal: Deal, deals: dict[str, Deal]) -> str | None:
    sibling_id = SIBLINGS.get(deal.id)
    if sibling_id is None or sibling_id not in deals:
        return None
    plan = deals[sibling_id].analyst_notes.split()[0].lower()
    return f"Same house as {sibling_id}, {plan} plan"


def latest_reactions(feedback: list[Feedback]) -> dict[str, Feedback]:
    latest: dict[str, Feedback] = {}
    for fb in sorted(feedback, key=lambda f: (f.created_at, f.id or 0)):
        latest[fb.deal_id] = fb
    return latest


def counts_against(fb: Feedback, signals: ClientSignals | None) -> bool:
    if signals is None:
        return True
    return not any(
        r.deal_id == fb.deal_id and (r.reason == "timing" or not r.counts_against_deal)
        for r in signals.feedback_reasons
    )


def feedback_parts(
    deal: Deal,
    market: Market,
    latest: dict[str, Feedback],
    deals: dict[str, Deal],
    markets: dict[str, Market],
    signals: ClientSignals | None,
) -> list[ScorePart]:
    parts: dict[str, ScorePart] = {}
    for other_id in sorted(latest):
        other = deals.get(other_id)
        if other is None or other.id == deal.id or other.market_id not in markets:
            continue
        fb = latest[other_id]
        same_market = other.market_id == market.id
        same_setting = markets[other.market_id].setting == market.setting
        if fb.reaction == "up" and same_market:
            key, text = "liked_market", f"Similar to {other.id}, which the client liked"
        elif fb.reaction == "up" and same_setting:
            key, text = "liked_setting", f"Same setting as {other.id}, which the client liked"
        elif fb.reaction == "down" and same_market and counts_against(fb, signals):
            key, text = "disliked_market", f"Same market as {other.id}, which the client passed on"
        else:
            continue
        parts.setdefault(key, ScorePart(key=key, points=WEIGHTS[key], text=text))
    return list(parts.values())
