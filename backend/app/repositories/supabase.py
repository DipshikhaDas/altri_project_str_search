from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, cast

from postgrest.types import CountMethod
from pydantic import BaseModel
from supabase import create_client

from app.models import CallSummary, Client, ClientSignals, Deal, Feedback, Market, SeedData


def _exact(value: Any) -> Any:
    if isinstance(value, float):
        return Decimal(repr(value))
    if isinstance(value, dict):
        return {key: _exact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_exact(item) for item in value]
    return value


def _row(model: BaseModel, exclude: set[str] | None = None) -> dict[str, Any]:
    return model.model_dump(mode="json", exclude=exclude)


class SupabaseRepository:
    def __init__(self, url: str, key: str) -> None:
        self.client = create_client(url, key)

    def _all(self, table: str, *order: str, client_id: str | None = None) -> list[dict[str, Any]]:
        query = self.client.table(table).select("*")
        if client_id is not None:
            query = query.eq("client_id", client_id)
        for column in order:
            query = query.order(column)
        return [_exact(row) for row in query.execute().data]

    def _one(self, table: str, column: str, value: str) -> dict[str, Any] | None:
        rows = self.client.table(table).select("*").eq(column, value).execute().data
        return _exact(rows[0]) if rows else None

    def _insert(self, table: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not rows:
            return []
        return cast(list[dict[str, Any]], self.client.table(table).insert(rows).execute().data)

    def list_markets(self) -> list[Market]:
        return [Market.model_validate(r) for r in self._all("markets", "id")]

    def list_deals(self) -> list[Deal]:
        return [Deal.model_validate(r) for r in self._all("deals", "id")]

    def list_clients(self) -> list[Client]:
        return [Client.model_validate(r) for r in self._all("clients", "id")]

    def get_client(self, client_id: str) -> Client | None:
        row = self._one("clients", "id", client_id)
        return Client.model_validate(row) if row else None

    def get_deal(self, deal_id: str) -> Deal | None:
        row = self._one("deals", "id", deal_id)
        return Deal.model_validate(row) if row else None

    def list_feedback(self, client_id: str | None = None) -> list[Feedback]:
        return [Feedback.model_validate(r) for r in self._all("feedback", "id", client_id=client_id)]

    def list_calls(self, client_id: str) -> list[CallSummary]:
        rows = self._all("call_summaries", "call_date", "id", client_id=client_id)
        return [CallSummary.model_validate(r) for r in rows]

    def get_signals(self, client_id: str) -> ClientSignals | None:
        row = self._one("client_signals", "client_id", client_id)
        return ClientSignals.model_validate(row["signals"]) if row else None

    def add_feedback(self, fb: Feedback) -> Feedback:
        (row,) = self._insert("feedback", [_row(fb, exclude={"id"})])
        return Feedback.model_validate(_exact(row))

    def save_signals(self, client_id: str, signals: ClientSignals) -> None:
        row = {
            "client_id": client_id,
            "signals": signals.model_dump(mode="json"),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        self.client.table("client_signals").upsert(row, on_conflict="client_id").execute()

    def seed(self, data: SeedData) -> None:
        self._insert("markets", [_row(m) for m in data.markets])
        self._insert("deals", [_row(d) for d in data.deals])
        self._insert("clients", [_row(c) for c in data.clients])
        self._insert("feedback", [_row(f, exclude={"id"}) for f in data.feedback])
        self._insert("call_summaries", [_row(c, exclude={"id"}) for c in data.calls])
        self._insert("data_issues", [_row(i) for i in data.issues])

    def is_seeded(self) -> bool:
        response = self.client.table("markets").select("id", count=CountMethod.exact).limit(1).execute()
        return bool(response.data)
