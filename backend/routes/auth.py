from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_sqlalchemy import db

from backend.exceptions import LoginAlreadyExist, WrongLoginOrPassword, UserIsNotActive
from backend.models import User
from backend.schemas.models import Token, UserCreate, UserLogin, UserResponse
from backend.utils.auth import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    get_password_hash,
    verify_password,
    get_current_admin_user
)


auth = APIRouter(prefix="/auth", tags=["authentication"])


@auth.post("/register", response_model=UserResponse)
async def register(user_data: UserCreate,
                   current_admin: User = Depends(get_current_admin_user)
                   ) -> UserResponse:
    existing_user = db.session.query(User).filter(User.user_login == user_data.user_login).first()

    if existing_user:
        raise LoginAlreadyExist(user_data.user_login)

    hashed_password = get_password_hash(user_data.password)

    user = User.create(
        session=db.session,
        user_login=user_data.user_login,
        password_hashed=hashed_password,
        role=user_data.role,
        is_active=True,
        
    )

    db.session.add(user)
    db.session.commit()
    db.session.refresh(user)

    return UserResponse.model_validate(user.__dict__)


@auth.post("/login", response_model=Token)
async def login(user_data: UserLogin):
    user = authenticate_user(user_data.user_login, user_data.password)

    if not user:
        raise WrongLoginOrPassword()

    if not user.is_active:
        raise UserIsNotActive(user.user_login)

    db.session.commit()

    # Создаем токены
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,  # добавляем refresh токен
        "token_type": "bearer",
    }


@auth.post("/refresh", response_model=Token)
async def refresh_token(refresh_token: str):
    """Обновление access токена с помощью refresh токена"""
    from backend.utils.auth import decode_token

    payload = decode_token(refresh_token)
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный refresh токен")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Неверный refresh токен")

    user = db.session.query(User).filter(User.id == int(user_id)).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Пользователь не найден или неактивен")

    new_access_token = create_access_token(data={"sub": str(user.id)})

    return {
        "access_token": new_access_token,
        "refresh_token": refresh_token,  # можно обновить и refresh токен если нужно
        "token_type": "bearer",
    }


# @auth.post("/logout")
# def logout():
#     """Выход пользователя (для JWT обычно клиентская сторона удаляет токен)"""
#     return {"message": "Успешный выход из системы"}

# @auth.get("/me", response_model=UserResponse)
# def get_current_user_info(current_user: User = Depends(get_current_user)):
#     """Получить информацию о текущем пользователе"""
#     return UserResponse.model_validate(
#         id=current_user.id,
#         username=current_user.user_login,
#         full_name=f"{current_user.first_name} {current_user.last_name}".strip(),
#         role=current_user.role,
#         is_active=current_user.is_active,
#         created_at=datetime.datetime.now()  # или created_at из модели
#     )
