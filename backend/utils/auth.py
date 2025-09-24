from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi_sqlalchemy import db
from jose import JWTError, jwt
from passlib.context import CryptContext

from backend.models import User
from backend.settings import get_settings


settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Проверяет пароль"""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str):
    """Хеширует пароль"""
    return print(pwd_context.hash(password))


def create_access_token(data: dict):
    """Создание JWT токена с ролью пользователя"""
    to_encode = data.copy()

    user_id = data.get("sub")
    if user_id:
        user = db.session.query(User).filter(User.id == int(user_id)).first()
        if user:
            to_encode["role"] = user.role.value

    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})

    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Создает refresh токен (дольше живет)"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=7)
    to_encode.update({"exp": expire, "type": "refresh"})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Получает текущего пользователя из JWT токена"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Не удалось подтвердить учетные данные",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(credentials.credentials, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception

        token_type = payload.get("type", "access")
        if token_type != "access":
            raise credentials_exception

    except JWTError:
        raise credentials_exception

    user = db.session.query(User).filter(User.id == int(user_id)).first()
    if user is None or not user.is_active:
        raise credentials_exception

    return user


def get_current_active_user(current_user: User = Depends(get_current_user)):
    """Проверяет, что пользователь активен"""
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Неактивный пользователь")
    return current_user


def authenticate_user(username: str, password: str) -> Optional[User]:
    """Аутентификация пользователя по логину и паролю"""
    user = db.session.query(User).filter(User.user_login == username).first()
    if not user:
        return None
    if not verify_password(password, user.password_hashed):
        return None
    return user


def decode_token(token: str) -> Optional[dict]:
    """Декодирует JWT токен без проверки исключений"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


def is_token_expired(token: str) -> bool:
    """Проверяет, истек ли срок действия токена"""
    payload = decode_token(token)
    if not payload:
        return True

    expire_timestamp = payload.get("exp")
    if not expire_timestamp:
        return True

    return datetime.utcnow() > datetime.fromtimestamp(expire_timestamp)


def get_current_admin_user(current_user: User = Depends(get_current_user)):
    """Проверяет, что пользователь - администратор"""
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Недостаточно прав. Требуется роль администратора"
        )
    return current_user


def get_current_editor_user(current_user: User = Depends(get_current_user)):
    """Проверяет, что пользователь - редактор или администратор"""

    if current_user.role.value not in ["editor", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав. Требуется роль редактора или администратора",
        )
    return current_user
