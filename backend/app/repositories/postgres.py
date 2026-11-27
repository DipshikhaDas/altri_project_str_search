import json
from collections.abc import Iterable
from decimal import Decimal
from functools import partial
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb, set_json_loads
from pydantic import BaseModel

from app.models import CallSummary, Client, ClientSignals, Deal, Feedback, Market, SeedData

MARKET_JSON = ("towns",)
DEAL_JSON = ("setup_items", "revenue", "comps", "highlights")
CLIENT_JSON = (
    "market_preferences",
    "avoid_markets",
    "setting_rank",
    "wow_factors",
    "preferred_market_ids",
    "avoid_market_ids",
)


def _row(model: BaseModel, json_columns: Iterable[str] = (), exclude: set[str] | None = None) -> dict[str, Any]:
    row = model.model_dump(exclude=exclude)
    as_json = model.model_dump(mode="json", include=set(json_columns))
    return row | {column: Jsonb(value) for column, value in as_json.items()}


def _insert(conn: psycopg.Connection[Any], table: str, row: dict[str, Any]) -> dict[str, Any] | None:
    columns = ", ".join(row)
    placeholders = ", ".join(f"%({column})s" for column in row)
    cursor = conn.execute(f"INSERT INTO {table} ({columns}) VALUES ({placeholders}) RETURNING *", row)
    return cursor.fetchone()


class PostgresRepository:
    def __init__(self, dsn: str) -> None:
        self.dsn = dsn

    def _connect(self) -> psycopg.Connection[dict[str, Any]]:
        conn = psycopg.connect(self.dsn, row_factory=dict_row)
        set_json_loads(partial(json.loads, parse_float=Decimal), conn)
        return conn

    def _all(self, query: str, params: Any = ()) -> list[dict[str, Any]]:
        with self._connect() as conn:
            return conn.execute(query, params).fetchall()

    def _one(self, query: str, params: tuple[Any, ...]) -> dict[str, Any] | None:
        with self._connect() as conn:
            return conn.execute(query, params).fetchone()

    def list_markets(self) -> list[Market]:
        return [Market.model_validate(r) for r in self._all("SELECT * FROM markets ORDER BY id")]

    def list_deals(self) -> list[Deal]:
        return [Deal.model_validate(r) for r in self._all("SELECT * FROM deals ORDER BY id")]

    def list_clients(self) -> list[Client]:
        return [Client.model_validate(r) for r in self._all("SELECT * FROM clients ORDER BY id")]

    def get_client(self, client_id: str) -> Client | None:
        row = self._one("SELECT * FROM clients WHERE id = %s", (client_id,))
        return Client.model_validate(row) if row else None

    def get_deal(self, deal_id: str) -> Deal | None:
        row = self._one("SELECT * FROM deals WHERE id = %s", (deal_id,))
        return Deal.model_validate(row) if row else None

    def list_feedback(self, client_id: str | None = None) -> list[Feedback]:
        rows = self._all(
            "SELECT * FROM feedback WHERE %(client_id)s::text IS NULL OR client_id = %(client_id)s ORDER BY id",
            {"client_id": client_id},
        )
        return [Feedback.model_validate(r) for r in rows]

    def list_calls(self, client_id: str) -> list[CallSummary]:
        rows = self._all("SELECT * FROM call_summaries WHERE client_id = %s ORDER BY call_date, id", (client_id,))
        return [CallSummary.model_validate(r) for r in rows]

    def get_signals(self, client_id: str) -> ClientSignals | None:
        row = self._one("SELECT signals FROM client_signals WHERE client_id = %s", (client_id,))
        return ClientSignals.model_validate(row["signals"]) if row else None

    def add_feedback(self, fb: Feedback) -> Feedback:
        with self._connect() as conn:
            row = _insert(conn, "feedback", _row(fb, exclude={"id"}))
        return Feedback.model_validate(row)

    def save_signals(self, client_id: str, signals: ClientSignals) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO client_signals (client_id, signals, updated_at) VALUES (%s, %s, now()) "
                "ON CONFLICT (client_id) DO UPDATE SET signals = EXCLUDED.signals, updated_at = now()",
                (client_id, Jsonb(signals.model_dump(mode="json"))),
            )

    def seed(self, data: SeedData) -> None:
        with self._connect() as conn:
            for market in data.markets:
                _insert(conn, "markets", _row(market, MARKET_JSON))
            for deal in data.deals:
                _insert(conn, "deals", _row(deal, DEAL_JSON))
            for client in data.clients:
                _insert(conn, "clients", _row(client, CLIENT_JSON))
            for fb in data.feedback:
                _insert(conn, "feedback", _row(fb, exclude={"id"}))
            for call in data.calls:
                _insert(conn, "call_summaries", _row(call, exclude={"id"}))
            for issue in data.issues:
                _insert(conn, "data_issues", _row(issue))

    def is_seeded(self) -> bool:
        row = self._one("SELECT EXISTS (SELECT 1 FROM markets) AS seeded", ())
        return bool(row and row["seeded"])
