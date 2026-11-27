import logging
from collections import Counter
from datetime import date

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.cleanup import resolve_market_names
from app.config import Settings, get_settings
from app.deps import get_http, get_repo, get_today
from app.markets import suggest_markets
from app.models import Client, ClientSignals
from app.recommendations import evaluate, ordered_market_ids, recommend, summarize
from app.repositories.base import Repository
from app.rules import budget_limit
from app.schemas import ClientDetail, ClientSummary, MarketSuggestion, Recommendations
from app.signals import refresh_signals

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/clients")


def require_client(client_id: str, repo: Repository = Depends(get_repo)) -> Client:
    client = repo.get_client(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.get("", response_model=list[ClientSummary])
def list_clients(repo: Repository = Depends(get_repo)) -> list[ClientSummary]:
    markets = {m.id: m for m in repo.list_markets()}
    counts = Counter(f.client_id for f in repo.list_feedback())
    return [summarize(c, markets, counts[c.id]) for c in repo.list_clients()]


@router.get("/{client_id}", response_model=ClientDetail)
def get_client(client: Client = Depends(require_client), repo: Repository = Depends(get_repo)) -> ClientDetail:
    markets = {m.id: m for m in repo.list_markets()}
    market_list = list(markets.values())
    return ClientDetail(
        client=client,
        feedback=repo.list_feedback(client.id),
        calls=repo.list_calls(client.id),
        signals=repo.get_signals(client.id),
        budget_limit=budget_limit(client),
        preferred_markets=[markets[m].name for m in ordered_market_ids(client.market_preferences, markets)],
        avoid_markets=[markets[m].name for m in ordered_market_ids(client.avoid_markets, markets)],
        unmatched_preferred=resolve_market_names(client.market_preferences, market_list)[1],
        unmatched_avoid=resolve_market_names(client.avoid_markets, market_list)[1],
    )


@router.get("/{client_id}/recommendations", response_model=Recommendations)
def get_recommendations(
    client: Client = Depends(require_client),
    repo: Repository = Depends(get_repo),
    today: date = Depends(get_today),
) -> Recommendations:
    markets = {m.id: m for m in repo.list_markets()}
    return recommend(
        client, repo.list_deals(), markets, repo.list_feedback(client.id), repo.get_signals(client.id), today
    )


@router.get("/{client_id}/markets", response_model=list[MarketSuggestion])
def get_markets(client: Client = Depends(require_client), repo: Repository = Depends(get_repo)) -> list[MarketSuggestion]:
    eligible = [d for d, _, rules in evaluate(client, repo.list_deals()) if not rules]
    return suggest_markets(client, repo.list_markets(), eligible, repo.get_signals(client.id))


@router.post("/{client_id}/signals", response_model=ClientSignals)
def generate_signals(
    client: Client = Depends(require_client),
    repo: Repository = Depends(get_repo),
    http: httpx.Client = Depends(get_http),
    today: date = Depends(get_today),
    settings: Settings = Depends(get_settings),
) -> ClientSignals:
    """Run the LLM for this client now. On any failure the old signals stay."""
    if not settings.openrouter_api_key:
        logger.warning("Signal generation for %s skipped: OPENROUTER_API_KEY is not set", client.id)
        raise HTTPException(status_code=503, detail="Signal generation is not configured")
    try:
        result = refresh_signals(repo, client.id, settings, http, today)
    except Exception:
        logger.exception("Signal generation failed for client %s", client.id)
        result = None
    signals = repo.get_signals(client.id) if result is not None else None
    if signals is None:
        raise HTTPException(status_code=502, detail="Signal generation failed")
    return signals
