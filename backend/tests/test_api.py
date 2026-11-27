from collections.abc import Iterator
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.deps import get_http, get_repo, get_today
from app.main import app
from app.models import ClientSignals, SeedData
from tests.helpers import make_settings
from tests.memory_repo import InMemoryRepository

TODAY = date(2026, 11, 23)


class Env:

    def __init__(self, cleaned: SeedData) -> None:
        self.repo = InMemoryRepository()
        self.repo.seed(cleaned)
        self.settings = make_settings(openrouter_api_key=None)
        self.llm_reply: httpx.Response = httpx.Response(500, json={})

    def http(self) -> Iterator[httpx.Client]:
        with httpx.Client(transport=httpx.MockTransport(lambda request: self.llm_reply)) as client:
            yield client


@pytest.fixture
def env(cleaned: SeedData) -> Iterator[Env]:
    state = Env(cleaned)
    app.dependency_overrides[get_repo] = lambda: state.repo
    app.dependency_overrides[get_today] = lambda: TODAY
    app.dependency_overrides[get_http] = state.http
    app.dependency_overrides[get_settings] = lambda: state.settings
    yield state
    app.dependency_overrides.clear()


@pytest.fixture
def api(env: Env) -> TestClient:
    return TestClient(app)


def llm_signals(**overrides: object) -> ClientSignals:
    base: dict[str, object] = {
        "preferred_settings": [], "preferred_market_ids": [], "avoided_market_ids": [],
        "wants_waterfront": None, "wants_newer_build": None, "avoid_party_markets": None,
        "max_cash": None, "deadline": None, "feedback_reasons": [], "evidence": [],
    }
    return ClientSignals.model_validate(base | overrides)


def post(api: TestClient, client_id: str, deal_id: str, reaction: str = "up", **extra: object) -> httpx.Response:
    response: httpx.Response = api.post(
        "/feedback", json={"client_id": client_id, "deal_id": deal_id, "reaction": reaction, **extra}
    )
    return response


def test_list_clients(api: TestClient) -> None:
    body = api.get("/clients").json()
    assert len(body) == 15
    c12 = next(c for c in body if c["id"] == "C-12")
    assert c12["top_markets"] == ["No preference"]
    assert c12["feedback_count"] == 0
    assert "eligible_count" not in c12  # the list does no deal math


def test_client_detail(api: TestClient) -> None:
    body = api.get("/clients/C-01").json()
    assert body["client"]["id"] == "C-01"
    assert "feedback" in body
    assert body["budget_limit"] == 330_000  # 300K flexible budget + 10%
    assert body["preferred_markets"][:2] == ["Poconos", "Blue Ridge"]  # in the client's order
    assert body["unmatched_avoid"] == ["Charlotte"]  # not one of our markets


def test_recommendations_split_every_deal_into_ranked_or_excluded(api: TestClient) -> None:
    body = api.get("/clients/C-01/recommendations").json()
    ranked = [r["deal_id"] for r in body["ranked"]]
    excluded = [e["deal_id"] for e in body["excluded"]]
    assert ranked and excluded
    assert not set(ranked) & set(excluded)
    assert len(ranked) + len(excluded) == 45
    for r in body["ranked"]:
        assert r["explanation"]
        assert r["numbers"]["cash_needed"] > 0
        assert set(r["numbers"]["coc"]) == {"low", "mid", "high"}
    for e in body["excluded"]:
        assert e["rules"]
        assert [r["rule"] for r in e["reasons"]] == e["rules"]
        assert all(r["text"] for r in e["reasons"])


def test_post_feedback_returns_stored_feedback(api: TestClient) -> None:
    response = post(api, "C-04", "D-101", comment="nice")
    assert response.status_code == 201
    body = response.json()
    assert body["id"] is not None
    assert body["created_at"] == "2026-11-23"
    assert body["comment"] == "nice"


def test_post_feedback_changes_next_recommendations(api: TestClient) -> None:
    before = api.get("/clients/C-04/recommendations").json()["ranked"]
    top = before[0]["deal_id"]
    assert post(api, "C-04", top, "down").status_code == 201
    after = api.get("/clients/C-04/recommendations").json()["ranked"]
    ids = [r["deal_id"] for r in after]
    assert after[ids.index(top)]["last_reaction"] == "down"
    assert ids.index(top) > 0


def test_generate_signals_saves_and_returns_them(api: TestClient, env: Env) -> None:
    env.settings = make_settings(openrouter_api_key="k")
    reply = llm_signals(preferred_settings=["beach_coastal"], max_cash=250_000)
    env.llm_reply = httpx.Response(200, json={"choices": [{"message": {"content": reply.model_dump_json()}}]})
    response = api.post("/clients/C-01/signals")
    assert response.status_code == 200
    assert response.json()["max_cash"] == 250_000
    assert env.repo.get_signals("C-01") == reply


def test_generate_signals_failure_keeps_old_signals(api: TestClient, env: Env) -> None:
    env.settings = make_settings(openrouter_api_key="k")
    old = llm_signals(max_cash=1)
    env.repo.save_signals("C-01", old)
    response = api.post("/clients/C-01/signals")  # the fake LLM answers 500
    assert response.status_code == 502
    assert env.repo.get_signals("C-01") == old


def test_generate_signals_without_key_is_503(api: TestClient) -> None:
    assert api.post("/clients/C-01/signals").status_code == 503
