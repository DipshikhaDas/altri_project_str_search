from datetime import date
from decimal import Decimal
from statistics import median

from app.models import Client, ClientSignals, Deal, Flag, Market, Setting
from app.ranking import PARTY_WORDS, SETTING_LABELS
from app.rules import budget_limit, percent, thousands

REVENUE_GAP = Decimal("0.15")


def top_setting(client: Client) -> Setting:
    return next(s for s, r in client.setting_rank.items() if r == 1)


def deadline_flag(deadline: date, today: date) -> Flag:
    days = (deadline - today).days
    if days < 0:
        return Flag(kind="deadline", level="warn", text="Deadline passed")
    if days == 0:
        return Flag(kind="deadline", level="info", text="Deadline today")
    return Flag(kind="deadline", level="info", text=f"Deadline {deadline:%b} {deadline.day}: {days} days left")


def inventory_flags(client: Client, eligible: list[Deal], markets: dict[str, Market]) -> list[Flag]:
    flags: list[Flag] = []
    top = top_setting(client)
    if not any(str(d.market_id) in markets and markets[str(d.market_id)].setting == top for d in eligible):
        text = f"No eligible deals in {SETTING_LABELS[top]}, the client's top setting."
        flags.append(Flag(kind="inventory_gap", level="warn", text=text))
    if client.wants_turnkey and not any(d.turnkey for d in eligible):
        flags.append(Flag(kind="inventory_gap", level="warn", text="No eligible turnkey deals, and the client wants turnkey."))
    return flags


def conflict_flag(client: Client, signals: ClientSignals) -> Flag | None:
    limit = budget_limit(client)
    if signals.max_cash is None or signals.max_cash >= limit:
        return None
    text = f"Check before sending: call says cash under {thousands(Decimal(signals.max_cash))}; profile limit {thousands(limit)}"
    return Flag(kind="conflict", level="warn", text=text)


def market_finder_flag(client: Client, signals: ClientSignals | None, markets: dict[str, Market]) -> Flag | None:
    if not client.preferred_market_ids:
        return Flag(kind="market_finder", level="info", text="No market preference: see suggested markets")
    if signals is None:
        return None
    new_markets = [m for m in signals.preferred_market_ids if m not in client.preferred_market_ids]
    new_settings = [s for s in signals.preferred_settings if s != top_setting(client)]
    names = [markets[m].name for m in new_markets if m in markets] + [SETTING_LABELS[s] for s in new_settings]
    if not names:
        return None
    return Flag(kind="market_finder", level="info", text=f"Signals show a shift: {', '.join(names)}")


def client_flags(
    client: Client,
    signals: ClientSignals | None,
    eligible: list[Deal],
    markets: dict[str, Market],
    today: date,
) -> list[Flag]:
    flags: list[Flag] = []
    if signals is not None and signals.deadline is not None:
        flags.append(deadline_flag(signals.deadline, today))
    flags += inventory_flags(client, eligible, markets)
    if signals is not None:
        conflict = conflict_flag(client, signals)
        if conflict is not None:
            flags.append(conflict)
    finder = market_finder_flag(client, signals, markets)
    if finder is not None:
        flags.append(finder)
    return flags


def revenue_flag(deal: Deal) -> Flag | None:
    tiers = deal.revenue
    if tiers.low == tiers.mid == tiers.high:
        return Flag(kind="revenue_confidence", level="info", text="Revenue estimate has no low-to-high range.")
    if not deal.comps:
        return None
    middle = median(c.revenue for c in deal.comps)
    gap = abs(tiers.mid - middle) / middle
    if gap > REVENUE_GAP:
        text = f"Revenue estimate is {percent(gap)} away from the comps median of {thousands(middle)}."
        return Flag(kind="revenue_confidence", level="info", text=text)
    return None


def deal_flags(deal: Deal, market: Market | None, signals: ClientSignals | None) -> list[Flag]:
    flags: list[Flag] = []
    if market is not None and any(w in market.typical_traveler.lower() for w in PARTY_WORDS):
        strong = signals is not None and bool(signals.avoid_party_markets)
        text = f"{market.name} draws party crowds."
        flags.append(Flag(kind="party_risk", level="warn" if strong else "info", text=text))
    revenue = revenue_flag(deal)
    if revenue is not None:
        flags.append(revenue)
    return flags
