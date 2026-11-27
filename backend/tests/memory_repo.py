from app.models import CallSummary, Client, ClientSignals, Deal, Feedback, Market, SeedData
from app.repositories.base import Repository


class InMemoryRepository:
    def __init__(self) -> None:
        self.markets: list[Market] = []
        self.deals: list[Deal] = []
        self.clients: list[Client] = []
        self.feedback: list[Feedback] = []
        self.calls: list[CallSummary] = []
        self.signals: dict[str, ClientSignals] = {}

    def list_markets(self) -> list[Market]:
        return list(self.markets)

    def list_deals(self) -> list[Deal]:
        return list(self.deals)

    def list_clients(self) -> list[Client]:
        return list(self.clients)

    def get_client(self, client_id: str) -> Client | None:
        return next((c for c in self.clients if c.id == client_id), None)

    def get_deal(self, deal_id: str) -> Deal | None:
        return next((d for d in self.deals if d.id == deal_id), None)

    def list_feedback(self, client_id: str | None = None) -> list[Feedback]:
        return [f for f in self.feedback if client_id is None or f.client_id == client_id]

    def list_calls(self, client_id: str) -> list[CallSummary]:
        calls = [c for c in self.calls if c.client_id == client_id]
        return sorted(calls, key=lambda c: (c.call_date, c.id or 0))

    def get_signals(self, client_id: str) -> ClientSignals | None:
        return self.signals.get(client_id)

    def add_feedback(self, fb: Feedback) -> Feedback:
        saved = fb.model_copy(update={"id": len(self.feedback) + 1})
        self.feedback.append(saved)
        return saved

    def save_signals(self, client_id: str, signals: ClientSignals) -> None:
        self.signals[client_id] = signals

    def seed(self, data: SeedData) -> None:
        self.markets = list(data.markets)
        self.deals = list(data.deals)
        self.clients = list(data.clients)
        self.feedback = [f.model_copy(update={"id": i}) for i, f in enumerate(data.feedback, 1)]
        self.calls = [c.model_copy(update={"id": i}) for i, c in enumerate(data.calls, 1)]

    def is_seeded(self) -> bool:
        return bool(self.markets)


_: Repository = InMemoryRepository()
