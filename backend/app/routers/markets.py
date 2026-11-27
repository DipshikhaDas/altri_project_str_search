from fastapi import APIRouter, Depends

from app.deps import get_repo
from app.models import Market
from app.repositories.base import Repository

router = APIRouter()


@router.get("/markets", response_model=list[Market])
def list_markets(repo: Repository = Depends(get_repo)) -> list[Market]:
    return repo.list_markets()
