from app.config import get_settings
from app.repositories.base import Repository
from app.repositories.postgres import PostgresRepository
from app.repositories.supabase import SupabaseRepository


def get_repository() -> Repository:
    settings = get_settings()
    if settings.db_backend == "supabase":
        if not settings.supabase_url or not settings.supabase_key:
            raise ValueError("DB_BACKEND=supabase requires SUPABASE_URL and SUPABASE_KEY")
        return SupabaseRepository(settings.supabase_url, settings.supabase_key)
    return PostgresRepository(settings.database_url)
