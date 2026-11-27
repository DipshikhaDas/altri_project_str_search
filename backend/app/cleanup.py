from app.models import Client, DataIssue, Deal, Market, SeedData

TOWN_ALIASES = {"st. augustine": "saint augustine", "mc gaheysville": "mcgaheysville"}
TOWN_TO_MARKET_EXTRA = {"lake harmony": "M-01"}
MARKET_ALIASES = {
    "smokies": ["M-02"],
    "shenandoah": ["M-04"],
    "upstate ny": ["M-05", "M-06"],
    "clearwater": ["M-08"],
}


def _key(value: str) -> str:
    return value.strip().lower()


def deal_market_id(city: str, markets: list[Market]) -> str | None:
    town = _key(city)
    town = TOWN_ALIASES.get(town, town)
    if town in TOWN_TO_MARKET_EXTRA:
        return TOWN_TO_MARKET_EXTRA[town]
    for market in markets:
        if town in (_key(t) for t in market.towns):
            return market.id
    return None


def _resolve_one(name: str, markets: list[Market]) -> list[str] | None:
    key = _key(name)
    if key == "all":
        return []
    if key == "florida":
        return [m.id for m in markets if m.state == "FL"]
    if key in MARKET_ALIASES:
        return MARKET_ALIASES[key]
    for market in markets:
        if _key(market.name) == key:
            return [market.id]
    return None


def resolve_market_names(names: list[str], markets: list[Market]) -> tuple[list[str], list[str]]:
    ids: set[str] = set()
    unresolved: list[str] = []
    for name in names:
        resolved = _resolve_one(name, markets)
        if resolved is None:
            unresolved.append(name)
        else:
            ids.update(resolved)
    return sorted(ids), unresolved


def _market_issues(client: Client, field: str, unresolved: list[str]) -> list[DataIssue]:
    return [
        DataIssue(
            record_id=client.id,
            field=field,
            raw_value=name,
            note="Market name could not be resolved to a market id",
        )
        for name in unresolved
    ]


def _clean_client(client: Client, markets: list[Market]) -> tuple[Client, list[DataIssue]]:
    preferred, unresolved_pref = resolve_market_names(client.market_preferences, markets)
    avoided, unresolved_avoid = resolve_market_names(client.avoid_markets, markets)
    cleaned = client.model_copy(
        update={"preferred_market_ids": preferred, "avoid_market_ids": avoided}
    )
    issues = _market_issues(client, "market_preferences", unresolved_pref)
    issues += _market_issues(client, "avoid_markets", unresolved_avoid)
    return cleaned, issues


def _deal_issues(deal: Deal, market_id: str | None) -> list[DataIssue]:
    issues: list[DataIssue] = []
    if market_id is None:
        issues.append(
            DataIssue(
                record_id=deal.id,
                field="city",
                raw_value=deal.city,
                note="City could not be mapped to a market",
            )
        )
    if deal.bedrooms is None:
        issues.append(
            DataIssue(
                record_id=deal.id,
                field="bedrooms",
                raw_value="null",
                note="Bedrooms missing in source data",
            )
        )
    return issues


def clean(raw: SeedData) -> SeedData:
    issues: list[DataIssue] = []
    deals: list[Deal] = []
    for deal in raw.deals:
        market_id = deal_market_id(deal.city, raw.markets)
        deals.append(deal.model_copy(update={"market_id": market_id}))
        issues += _deal_issues(deal, market_id)
    clients: list[Client] = []
    for client in raw.clients:
        cleaned, client_issues = _clean_client(client, raw.markets)
        clients.append(cleaned)
        issues += client_issues
    return raw.model_copy(update={"deals": deals, "clients": clients, "issues": issues})
