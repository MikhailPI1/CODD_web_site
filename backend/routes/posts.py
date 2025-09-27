from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi_sqlalchemy import db

from backend.models.db import Posts, Sections
from backend.schemas.models import ListPostResponse, PostCreate, PostResponse, PostStatus, PostUpdate, UserResponse
from backend.utils.auth import get_current_user


posts = APIRouter(prefix="/admin/posts", tags=["admin-posts"])


@posts.post("/", response_model=PostResponse)
async def create_post(post_data: PostCreate, current_user: UserResponse = Depends(get_current_user)) -> PostResponse:
    """Создание нового поста (для редакторов)"""

    if current_user.role.value not in ["editor", "admin"]:
        raise HTTPException(status_code=403, detail="Требуются права редактора")

    # Проверяем существование секции
    section = None
    if post_data.section_id:
        section = Sections.get(post_data.section_id, session=db.session)
        if not section:
            raise HTTPException(status_code=404, detail="Секция не найдена")

    # Создаем пост
    post = Posts.create(
        session=db.session,
        name=post_data.name,
        section_id=post_data.section_id,
        contents=post_data.contents,
        uploaded_by_id=current_user.id,
    )

    db.session.commit()
    db.session.refresh(post)

    return PostResponse.model_validate(post.__dict__)


@posts.get("/", response_model=ListPostResponse)
async def get_posts(
    status: Optional[PostStatus] = Query(None, description="Фильтр по статусу"),
    section_id: Optional[int] = Query(None, description="Фильтр по секции"),
    limit: int = Query(20, description="Количество постов"),
    offset: int = Query(0, description="Смещение"),
    current_user: UserResponse = Depends(get_current_user),
) -> ListPostResponse:
    """Получение списка постов"""
    if current_user.role.value not in ["editor", "admin"]:
        raise HTTPException(status_code=403, detail="Требуются права редактора")

    query = Posts.query(session=db.session)

    if section_id:
        query = query.filter(Posts.section_id == section_id)

    posts = query.order_by(Posts.created_at.desc()).offset(offset).limit(limit).all()
    posts = [PostResponse.model_validate(post) for post in posts]

    return ListPostResponse(posts=posts)


@posts.get("/{post_id}", response_model=PostResponse)
async def get_post(post_id: int, current_user: UserResponse = Depends(get_current_user)) -> PostResponse:
    """Получение конкретного поста"""
    if current_user.role.value not in ["editor", "admin"]:
        raise HTTPException(status_code=403, detail="Требуются права редактора")

    post = Posts.get(post_id, session=db.session)
    if not post:
        raise HTTPException(status_code=404, detail="Пост не найден")

    return PostResponse.model_validate(post)



@posts.delete("/{post_id}")
async def delete_post(post_id: int, current_user: UserResponse = Depends(get_current_user)):
    """Удаление поста"""

    if current_user.role.value not in ["editor", "admin"]:
        raise HTTPException(status_code=403, detail="Требуются права редактора")

    post = Posts.get(post_id, session=db.session)
    if not post:
        raise HTTPException(status_code=404, detail="Пост не найден")

    # Проверяем права (только автор или админ)
    if post.uploaded_by_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Можно удалять только свои посты")

    db.session.delete(post)
    db.session.commit()

    return {"message": "Пост успешно удален", "ru": "Пост успешно удален"}
