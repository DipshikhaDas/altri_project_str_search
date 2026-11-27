import logging
from datetime import date

import httpx
from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.deps import get_http, get_repo, get_today
from app.models import Feedback
from app.repositories.base import Repository
from app.schemas import FeedbackIn
from app.signals import refresh_signals

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/feedback", response_model=Feedback, status_code=201)
def post_feedback(
    body: FeedbackIn,
    repo: Repository = Depends(get_repo),
    http: httpx.Client = Depends(get_http),
    today: date = Depends(get_today),
    settings: Settings = Depends(get_settings),
) -> Feedback:
    if repo.get_client(body.client_id) is None:
        raise HTTPException(status_code=404, detail="Client not found")
    if repo.get_deal(body.deal_id) is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    saved = repo.add_feedback(Feedback(**body.model_dump(), created_at=today))
    try:
        refresh_signals(repo, body.client_id, settings, http, today)
    except Exception:
        logger.exception("Signal refresh failed for client %s", body.client_id)
    return saved
