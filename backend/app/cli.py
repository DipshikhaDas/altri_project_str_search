import argparse
import json
import logging
import sys
from datetime import date
from pathlib import Path

import httpx
import psycopg

from app.cleanup import clean
from app.config import Settings, get_settings
from app.data_loader import load_raw
from app.main import app
from app.models import ClientSignals
from app.repositories import get_repository
from app.repositories.base import Repository
from app.signals import refresh_signals

logger = logging.getLogger(__name__)

SCHEMA_PATH = Path(__file__).parent.parent / "db" / "schema.sql"


def run_migrate(dsn: str) -> None:
    with psycopg.connect(dsn) as conn:
        conn.execute(SCHEMA_PATH.read_text())


def load_fixture(fixtures_dir: Path) -> dict[str, ClientSignals]:
    path = fixtures_dir / "signals.json"
    if not path.exists():
        logger.warning("No signals fixture; clients start without signals")
        return {}
    raw = json.loads(path.read_text())
    return {cid: ClientSignals.model_validate(s) for cid, s in raw.items()}


def run_seed(repo: Repository, settings: Settings, http: httpx.Client, today: date) -> str:
    if repo.is_seeded():
        return "Already seeded; nothing written."
    repo.seed(clean(load_raw(settings.data_dir)))
    clients = repo.list_clients()
    
    fixture = load_fixture(settings.fixtures_dir)
    for c in clients:
        if c.id in fixture:
            repo.save_signals(c.id, fixture[c.id])
        else:
            logger.info("No fixture signals for client %s", c.id)
    return f"Seeded {len(clients)} clients."


def load_priority(fixtures_dir: Path) -> list[str]:
    path = fixtures_dir / "signals_priority.json"
    if not path.exists():
        return []
    ids: list[str] = json.loads(path.read_text())
    return ids


def pick_clients(
    repo: Repository, priority: list[str], requested: list[str] | None, refresh_all: bool, limit: int
) -> list[str]:
    ids = [c.id for c in repo.list_clients()]
    if refresh_all:
        return ids
    if requested:
        unknown = [cid for cid in requested if cid not in ids]
        if unknown:
            raise SystemExit(f"Unknown client ids: {', '.join(unknown)}")
        return requested
    rank = {cid: i for i, cid in enumerate(priority)}
    ordered = sorted(ids, key=lambda cid: (rank.get(cid, len(rank)), cid))
    return [cid for cid in ordered if repo.get_signals(cid) is None][:limit]


def run_signals(
    repo: Repository, settings: Settings, http: httpx.Client, today: date, client_ids: list[str]
) -> str:
    if not settings.openrouter_api_key:
        raise SystemExit("OPENROUTER_API_KEY is required for the signals command")
    if not client_ids:
        return "No clients to refresh: all have signals. Use CLIENTS=... or make signals-all."
    fixture = {cid: s.model_dump(mode="json") for cid, s in load_fixture(settings.fixtures_dir).items()}
    prompt = completion = 0
    for cid in client_ids:
        result = refresh_signals(repo, cid, settings, http, today)
        refreshed = repo.get_signals(cid) if result is not None else None
        if result is not None and refreshed is not None:
            prompt += result.prompt_tokens
            completion += result.completion_tokens
            fixture[cid] = refreshed.model_dump(mode="json")
    settings.fixtures_dir.mkdir(parents=True, exist_ok=True)
    (settings.fixtures_dir / "signals.json").write_text(
        json.dumps(fixture, sort_keys=True, indent=2) + "\n"
    )
    average = (prompt + completion) // len(client_ids)
    return (
        f"Refreshed {', '.join(client_ids)}. "
        f"Tokens: clients={len(client_ids)}, prompt={prompt}, completion={completion}, per client avg={average}"
    )


def openapi_json() -> str:
    return json.dumps(app.openapi())


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    commands = parser.add_subparsers(dest="command", required=True)
    migrate = commands.add_parser("migrate")
    migrate.add_argument("--supabase", action="store_true")
    for name in ("seed", "openapi"):
        commands.add_parser(name)
    signals_cmd = commands.add_parser("signals")
    which = signals_cmd.add_mutually_exclusive_group()
    which.add_argument("--clients", help="comma-separated client ids, e.g. C-01,C-05")
    which.add_argument("--all", action="store_true", help="refresh every client")
    signals_cmd.add_argument("--limit", type=int, default=2, help="default batch size (default 2)")
    args = parser.parse_args()
    settings = get_settings()
    if args.command == "openapi":
        print(openapi_json())
    elif args.command == "migrate":
        dsn = settings.supabase_db_url if args.supabase else settings.database_url
        if not dsn:
            sys.exit(f"{'SUPABASE_DB_URL' if args.supabase else 'DATABASE_URL'} is not set")
        run_migrate(dsn)
    elif args.command == "seed":
        with httpx.Client(timeout=60) as http:
            print(run_seed(get_repository(), settings, http, date.today()))
    else:
        repo = get_repository()
        requested = args.clients.split(",") if args.clients else None
        client_ids = pick_clients(repo, load_priority(settings.fixtures_dir), requested, args.all, args.limit)
        with httpx.Client(timeout=60) as http:
            print(run_signals(repo, settings, http, date.today(), client_ids))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
