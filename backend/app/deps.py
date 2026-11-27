from collections.abc import Iterator
from datetime import date

import httpx

from app.repositories import get_repository
from app.repositories.base import Repository


def get_repo() -> Repository:
    return get_repository()


def get_http() -> Iterator[httpx.Client]:
    with httpx.Client(timeout=20) as http:
        yield http


def get_today() -> date:
    return date.today()
