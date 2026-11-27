from collections import Counter

from app.models import Client, ClientSignals, Deal, Market
from app.ranking import SETTING_LABELS
from app.schemas import MarketSuggestion

SUGGESTION_COUNT = 3
SETTING_FIT_PHRASES = {1: "top setting", 2: "second-choice setting", 3: "third-choice setting"}


def suggestion(
    market: Market, client: Client, signals: ClientSignals | None, eligible_count: int
) -> MarketSuggestion:
    rank = client.setting_rank[market.setting]
    score = float(4 - rank)
    reasons = [f"{SETTING_LABELS[market.setting]} is the client's {SETTING_FIT_PHRASES[rank]}"]
    if signals is not None and market.setting in signals.preferred_settings:
        score += 1
        reasons.append("Matches the setting the client mentioned lately")
    in_profile = market.id in client.preferred_market_ids
    in_signals = signals is not None and market.id in signals.preferred_market_ids
    if in_profile or in_signals:
        score += 1
        reasons.append("Already a preferred market" if in_profile else "Client asked about it lately")
    score += eligible_count * 0.5
    if eligible_count:
        reasons.append(f"{eligible_count} eligible {'deal' if eligible_count == 1 else 'deals'} for this client")
    score += float(market.annual_appreciation) * 20
    reasons.append(f"{float(market.annual_appreciation) * 100:.1f}% yearly appreciation")
    return MarketSuggestion(
        market_id=market.id,
        name=market.name,
        setting=market.setting,
        score=score,
        eligible_count=eligible_count,
        reasons=reasons,
    )


def suggest_markets(
    client: Client, markets: list[Market], eligible: list[Deal], signals: ClientSignals | None
) -> list[MarketSuggestion]:
    avoided = set(client.avoid_market_ids)
    if signals is not None:
        avoided |= set(signals.avoided_market_ids)
    counts = Counter(d.market_id for d in eligible)
    options = [suggestion(m, client, signals, counts[m.id]) for m in markets if m.id not in avoided]
    return sorted(options, key=lambda s: (-s.score, s.market_id))[:SUGGESTION_COUNT]
