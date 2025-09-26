from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_sqlalchemy import db

from backend.models import User
from backend.schemas.models import Token, UserCreate, UserLogin, UserResponse
from backend.settings import get_settings
from backend.utils.auth import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    get_current_admin_user,
    get_password_hash,
)


settings = get_settings()


profile = APIRouter(prefix="/profile", tags=["authentication"])
