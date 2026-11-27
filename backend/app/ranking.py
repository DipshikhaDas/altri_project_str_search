from decimal import Decimal

from pydantic import BaseModel

from app.deal_math import DealNumbers
from app.feedback import feedback_parts, latest_reactions
from app.models import Client, ClientSignals, Deal, Feedback, Market, ScorePart
from app.rules import percent, thousands
from app.weights import WEIGHTS

WOW_KEYWORDS = {
    "views": ["view"],
    "waterfront": ["waterfront", "lake", "dock", "beach"],
    "seclusion": ["privacy", "secluded", "wooded"],
    "unique": ["log-cabin", "sauna", "unique"],
}
WOW_PHRASES = {"views": "the views", "waterfront": "the water", "seclusion": "the privacy", "unique": "the unique touches"}
NEWER_BUILD = "newer build"
PARTY_WORDS = ["bachelor", "spring-break", "party"]
RENOVATION_THRESHOLD = Decimal("0.10")
SETTING_LABELS = {"lake_mountain": "Lake & mountain", "beach_coastal": "Beach & coastal", "urban_hybrid": "Urban hybrid"}
NAMES_WITH_THE = {"Poconos", "Smoky Mountains", "Blue Ridge", "Shenandoah Valley", "Catskills", "Finger Lakes"}


class ScoredDeal(BaseModel):
    deal_id: str
    score: float
    parts: list[ScorePart]
    explanation: str


def focus_metric(deal: Deal, market: Market | None, client: Client, n: DealNumbers) -> tuple[Decimal, Decimal]:
    if client.main_focus == "cash_flow":
        return n.coc.low, n.coc.mid
    if client.main_focus == "tax_savings":
        return deal.est_year1_tax_savings / n.cash_needed, Decimal(0)
    if client.main_focus == "appreciation":
        growth = market.annual_appreciation if market else Decimal(0)
        return deal.purchase_price * growth / n.cash_needed, Decimal(0)
    if market is None:
        return Decimal(0), n.cash_flow.low
    preferred = 1 if market.id in client.preferred_market_ids else 0
    return Decimal(4 - client.setting_rank[market.setting] + preferred), n.cash_flow.low


def percentiles(metrics: dict[str, tuple[Decimal, Decimal]]) -> dict[str, float]:
    if len(metrics) == 1:
        return {deal_id: 1.0 for deal_id in metrics}
    span = len(metrics) - 1
    return {
        deal_id: sum(1 for other in metrics.values() if other < value) / span
        for deal_id, value in metrics.items()
    }


def scaled(metrics: dict[str, tuple[Decimal, Decimal]]) -> dict[str, float]:
    """Each deal's main metric on a 0-1 line from the worst to the best deal, so points follow the real gap."""
    values = {deal_id: metric[0] for deal_id, metric in metrics.items()}
    low, high = min(values.values()), max(values.values())
    if high == low:
        return {deal_id: 1.0 for deal_id in values}
    return {deal_id: float((value - low) / (high - low)) for deal_id, value in values.items()}


def focus_shares(client: Client, metrics: dict[str, tuple[Decimal, Decimal]]) -> dict[str, float]:
    """Money focuses are scaled by value. Lifestyle's setting score is a category, so it keeps rank order."""
    return percentiles(metrics) if client.main_focus == "lifestyle" else scaled(metrics)


def has_keyword(deal: Deal, keywords: list[str]) -> bool:
    return any(k in h.lower() for h in deal.highlights for k in keywords)


def market_label(market: Market) -> str:
    return f"the {market.name}" if market.name in NAMES_WITH_THE else market.name


def part(key: str, text: str) -> ScorePart:
    return ScorePart(key=key, points=WEIGHTS[key], text=text)


def renovation_part(deal: Deal, client: Client) -> ScorePart | None:
    ratio = deal.setup_cost / deal.purchase_price
    if ratio <= RENOVATION_THRESHOLD:
        return None
    if client.renovation_appetite == "light":
        return part("renovation_misfit", f"Setup is {percent(ratio)} of price, a lot for a light-touch client.")
    if client.renovation_appetite == "heavy":
        return part("renovation_fit", f"Setup is {percent(ratio)} of price, a project the client is up for.")
    return None


def structured_parts(deal: Deal, market: Market, client: Client) -> list[ScorePart]:
    parts: list[ScorePart] = []
    if market.id in client.preferred_market_ids:
        parts.append(part("preferred_market", f"In {market_label(market)}, a preferred market."))
    rank = client.setting_rank[market.setting]
    label = SETTING_LABELS[market.setting]
    if rank == 1:
        parts.append(part("setting_rank_1", f"{label}, the client's top setting."))
    elif rank == 2:
        parts.append(part("setting_rank_2", f"{label}, the client's second-choice setting."))
    wow = [w for w in client.wow_factors if has_keyword(deal, WOW_KEYWORDS.get(w, [w]))]
    if wow:
        parts.append(part("wow", f"Has {' and '.join(WOW_PHRASES.get(w, w) for w in wow)} you asked for."))
    renovation = renovation_part(deal, client)
    if renovation is not None:
        parts.append(renovation)
    if client.wants_turnkey:
        if deal.turnkey:
            parts.append(part("turnkey_match", "Turnkey, as the client wants."))
        else:
            parts.append(part("turnkey_miss", "Not turnkey, and the client wants turnkey."))
    return parts


def signal_parts(deal: Deal, market: Market, n: DealNumbers, signals: ClientSignals) -> list[ScorePart]:
    parts: list[ScorePart] = []
    if market.setting in signals.preferred_settings:
        parts.append(part("signal_setting", f"{SETTING_LABELS[market.setting]} matches what the client said lately."))
    if market.id in signals.preferred_market_ids:
        parts.append(part("signal_market", f"Client asked about {market_label(market)}."))
    if market.id in signals.avoided_market_ids:
        parts.append(part("signal_avoid_market", f"Client said to avoid {market_label(market)}."))
    if signals.wants_waterfront and has_keyword(deal, WOW_KEYWORDS["waterfront"]):
        parts.append(part("signal_waterfront", "On the water, which the client wants."))
    if signals.wants_newer_build and has_keyword(deal, [NEWER_BUILD]):
        parts.append(part("signal_newer", "Newer build, as the client asked."))
    if signals.avoid_party_markets and any(w in market.typical_traveler.lower() for w in PARTY_WORDS):
        parts.append(part("signal_party", "Draws party crowds, which the client wants to avoid."))
    if signals.max_cash is not None and n.cash_needed > signals.max_cash:
        cap = thousands(Decimal(signals.max_cash))
        parts.append(part("signal_over_cash", f"Over the {cap} cash cap from the call."))
    return parts


def fit_parts(
    deal: Deal, market: Market | None, client: Client, numbers: DealNumbers, signals: ClientSignals | None
) -> list[ScorePart]:
    if market is None:
        return []
    parts = structured_parts(deal, market, client)
    if signals is not None:
        parts += signal_parts(deal, market, numbers, signals)
    return parts


def headline(client: Client, deal: Deal, market: Market | None, n: DealNumbers, show_rank: bool = False) -> str:
    if client.main_focus == "cash_flow":
        return f"CoC {percent(n.coc.low)} on low revenue"
    ratio = focus_metric(deal, market, client, n)[0]
    if client.main_focus == "tax_savings":
        return f"Tax savings {thousands(deal.est_year1_tax_savings)}, {percent(ratio)} of cash"
    if client.main_focus == "appreciation":
        return f"Equity growth {percent(ratio)} of cash per year"
    if market is None:
        return f"Cash flow {thousands(n.cash_flow.low)} on low revenue"
    rank = f" (client's #{client.setting_rank[market.setting]})" if show_rank else ""
    setting = f"{SETTING_LABELS[market.setting]}{rank}, cash flow"
    return f"{setting} {thousands(n.cash_flow.low)} on low revenue"


def explanation(headline: str, parts: list[ScorePart]) -> str:
    top = sorted((p for p in parts if p.key != "focus"), key=lambda p: -abs(p.points))[:2]
    return " ".join(f"{s.rstrip('.')}." for s in [headline, *(p.text for p in top)])


def rank(
    client: Client,
    eligible: list[tuple[Deal, DealNumbers]],
    markets: dict[str, Market],
    deals: dict[str, Deal],
    feedback: list[Feedback],
    signals: ClientSignals | None,
) -> list[ScoredDeal]:
    latest = latest_reactions([f for f in feedback if f.client_id == client.id])
    market_of = {d.id: markets.get(str(d.market_id)) for d, _ in eligible}
    pct = focus_shares(client, {d.id: focus_metric(d, market_of[d.id], client, n) for d, n in eligible})
    scored: list[ScoredDeal] = []
    for d, n in eligible:
        market = market_of[d.id]
        lead = headline(client, d, market, n)
        parts = [
            ScorePart(key="focus", points=WEIGHTS["focus"] * pct[d.id], text=lead),
            *fit_parts(d, market, client, n, signals),
            *(feedback_parts(d, market, latest, deals, markets, signals) if market else []),
        ]
        score = sum(p.points for p in parts)
        scored.append(ScoredDeal(deal_id=d.id, score=score, parts=parts, explanation=explanation(lead, parts)))
    return sorted(scored, key=lambda s: (s.deal_id in latest, -s.score, s.deal_id))
