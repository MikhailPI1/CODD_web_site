from fastapi import APIRouter

from backend.settings import get_settings


settings = get_settings()


profile = APIRouter(prefix="/profile", tags=["authentication"])
