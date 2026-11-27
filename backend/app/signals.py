import logging
from datetime import date

import httpx

from app.config import Settings
from app.llm import LlmResult, extract
from app.models import CallSummary, Client, ClientSignals, Feedback, Market
from app.repositories.base import Repository

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You extract client preference signals for a short-term-rental investment advisor. "
    "Extract only what the text supports; leave unknown values null or empty. "
    "Use market ids from the given market list only. "
    "Resolve relative or partial dates using the dates provided. "
    "Quote evidence verbatim from the text. "
    "Set each evidence.signal to the exact field name it supports (e.g. max_cash, deadline, preferred_market_ids). "
    "Treat sarcasm and templated comments carefully."
)


def build_messages(
    client: Client,
    calls: list[CallSummary],
    feedback: list[Feedback],
    markets: list[Market],
    today: date,
) -> list[dict[str, str]]:
    lines = [
        f"Today: {today.isoformat()}",
        f"Client {client.id} ({client.name}) onboarded {client.onboarded_at.isoformat()}",
        f"Notes: {client.notes}",
        "Calls:",
        *(f"- {c.call_date.isoformat()}: {c.summary}" for c in calls),
        "Feedback:",
        *(
            f"- {f.created_at.isoformat()} {f.deal_id} {f.reaction}: {f.comment or ''}"
            for f in feedback
        ),
        "Markets:",
        *(f"- {m.id} | {m.name} | {m.setting}" for m in markets),
    ]
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": "\n".join(lines)},
    ]


def sanitize(signals: ClientSignals, market_ids: set[str], deal_ids: set[str]) -> ClientSignals:
    return signals.model_copy(
        update={
            "preferred_market_ids": [m for m in signals.preferred_market_ids if m in market_ids],
            "avoided_market_ids": [m for m in signals.avoided_market_ids if m in market_ids],
            "feedback_reasons": [r for r in signals.feedback_reasons if r.deal_id in deal_ids],
        }
    )


def refresh_signals(
    repo: Repository, client_id: str, settings: Settings, http: httpx.Client, today: date
) -> LlmResult | None:
    if not settings.openrouter_api_key:
        return None
    client = repo.get_client(client_id)
    if client is None:
        logger.warning("Signal refresh skipped, unknown client %s", client_id)
        return None
    markets = repo.list_markets()
    messages = build_messages(
        client, repo.list_calls(client_id), repo.list_feedback(client_id), markets, today
    )
    result = extract(messages, http, settings.openrouter_api_key, settings.openrouter_model)
    if result is None:
        logger.warning("Signal refresh failed for client %s", client_id)
        return None
    deal_ids = {d.id for d in repo.list_deals()}
    clean = sanitize(result.signals, {m.id for m in markets}, deal_ids)
    repo.save_signals(client_id, clean)
    return result
