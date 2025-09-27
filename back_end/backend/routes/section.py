import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi_sqlalchemy import db

from backend.models.db import Posts, Sections
from backend.schemas.models import ListSectionResponse, SectionResponse, UserResponse
from backend.exceptions import ObjectNotFound
from backend.utils.auth import get_current_user


sections = APIRouter(prefix="/admin/sections", tags=["sections"])


@sections.get("/", response_model=ListSectionResponse)
async def get_sections(
    offset: int = 0, limit: int = 100, current_user: UserResponse = Depends(get_current_user)
) -> ListSectionResponse:
    """Получение списка секций с пагинацией"""

    sections_list = db.session.query(Sections).offset(offset).limit(limit).all()
    sections = [SectionResponse.model_validate(section.__dict__) for section in sections_list]

    return ListSectionResponse(sections=sections)


@sections.get("/{section_id}", response_model=SectionResponse)
async def get_section(section_id: int, current_user: UserResponse = Depends(get_current_user)) -> SectionResponse:
    """Получение конкретной секции по ID"""

    section = Sections.get(section_id, session=db.session)
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Секция с ID {section_id} не найдена")

    return SectionResponse.model_validate(section.__dict__)


@sections.post("/", response_model=SectionResponse)
async def create_section(
    name: str, section_type: str, current_user: UserResponse = Depends(get_current_user)
) -> SectionResponse:
    """Создание новой секции"""


    existing_section = db.session.query(Sections).filter(Sections.name == name).first()

    if existing_section:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Секция с таким названием уже существует")

    section = Sections.create(session=db.session, name=name, section_type=section_type)

    db.session.commit()
    db.session.refresh(section)

    return SectionResponse.model_validate(section.__dict__)


@sections.put("/{section_id}", response_model=SectionResponse)
async def update_section(
    section_id: int, name: str, section_type: str, current_user: UserResponse = Depends(get_current_user)
) -> SectionResponse:
    """Обновление секции"""

    if current_user.role.value != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Требуются права администратора")

    section = Sections.get(section_id, session=db.session)
    if not section:
        raise ObjectNotFound(Sections, section_id)

    if name and name != section.name:
        existing_section = (
            db.session.query(Sections)
            .filter(Sections.name == name, Sections.id != section_id)
            .first()
        )

        if existing_section:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Секция с таким названием уже существует"
            )

    update_data = {}
    if name != section.name:
        update_data["name"] = name
    if section_type != section.section_type:
        update_data["section_type"] = section_type

    if update_data:
        section = Sections.update(
            id=section_id,
            session=db.session,
            **update_data
        )
        db.session.commit()
        db.session.refresh(section)
    else:
        db.session.refresh(section)

    return SectionResponse.model_validate(section.__dict__)

    return SectionResponse.model_validate(section.__dict__)


@sections.delete("/{section_id}")
async def delete_section(section_id: int, current_user: UserResponse = Depends(get_current_user)):
    """Удаление секции"""

    section = Sections.get(section_id, session=db.session)
    if not section:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Секция с ID {section_id} не найдена")

    # Проверяем, есть ли связанные посты
    posts_count = Posts.query(session=db.session).filter(Posts.section_id == section_id).count()
    if posts_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Невозможно удалить секцию. В ней содержится {posts_count} постов. "
            "Сначала переместите или удалите посты.",
        )

    # Удаляем секцию
    db.session.delete(section)
    db.session.commit()

    return {"message": "Секция успешно удалена", "section_id": section_id}
