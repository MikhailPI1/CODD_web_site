import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Query
from fastapi_sqlalchemy import db
from sqlalchemy import inspect, text, table, literal_column

from backend.models.template import Template
from backend.models.template.initialization import process_uploaded_file
from backend.schemas.base import StatusResponseModel
from backend.schemas.models import UserResponse
from backend.utils.auth import get_current_user
from backend.settings import get_settings


settings = get_settings()


admin_document = APIRouter(prefix="/admin/data", tags=["admin-data"])


@admin_document.post("/process-file", response_model=StatusResponseModel)
async def process_data_file(
    file: UploadFile = File(..., description="CSV или XLSX файл для обработки"),
    table_name: Optional[str] = Form(None, description="Кастомное название таблицы"),
    current_user: UserResponse = Depends(get_current_user),
) -> StatusResponseModel:
    """
    Загрузка и обработка CSV/XLSX файлов (только для админов)
    """
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен. Требуются права администратора")

    # Проверяем тип файла
    if not file.filename or not file.filename.lower().endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Недопустимый тип файла. Разрешены: CSV, XLSX, XLS")

    upload_dir = os.path.join(settings.UPLOAD_DIR, "admin_data")
    os.makedirs(upload_dir, exist_ok=True)

    file_extension = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(upload_dir, unique_filename)

    # Сохраняем файл
    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    try:
        # Обрабатываем файл через существующую логику
        template, model_class = process_uploaded_file(file_path=file_path, session=db.session, custom_name=table_name)

        # Получаем количество загруженных записей
        record_count = db.session.query(model_class).count()

        return StatusResponseModel(
            status="Success",
            message=f"Файл успешно обработан. Таблица: {template.name}. Записей: {record_count}",
            ru=f"Файл успешно обработан. Таблица: {template.name}. Записей: {record_count}",
        )

    except Exception as e:
        # Удаляем временный файл в случае ошибки
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Ошибка при обработке файла: {str(e)}")


@admin_document.get("/templates")
async def get_templates(current_user: UserResponse = Depends(get_current_user)):
    """Получить список всех шаблонов"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    templates = Template.query(session=db.session).all()

    return {
        "templates": [
            {
                "id": t.id,
                "name": t.name,
                "description": t.description or "",
                "fields": t.fields,
                "fields_order": t.fields_order,
            }
            for t in templates
        ]
    }


@admin_document.get("/tables")
async def get_processed_tables(current_user: UserResponse = Depends(get_current_user)):
    """Получить список всех таблиц в БД"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    inspector = inspect(db.session.get_bind())

    # Получаем все таблицы, исключая системные
    all_tables = inspector.get_table_names()
    user_tables = [t for t in all_tables if not t.startswith('sqlite_') and t != 'alembic_version']

    return {"tables": user_tables}


@admin_document.get("/table/{table_name}/data")
async def get_table_data(table_name: str, limit: int = 100, current_user: UserResponse = Depends(get_current_user)):
    """Получить данные из конкретной таблицы"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    try:
        inspector = inspect(db.session.get_bind())

        if not inspector.has_table(table_name):
            raise HTTPException(status_code=404, detail=f"Таблица {table_name} не найдена")

        # Получаем данные из таблицы
        result = db.session.execute(text(f"SELECT * FROM {table_name} LIMIT {limit}"))
        columns = result.keys()
        data = [dict(zip(columns, row)) for row in result]

        # Получаем общее количество записей
        count_result = db.session.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
        total_count = count_result.scalar()

        return {"table_name": table_name, "total_records": total_count, "limit": limit, "data": data}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении данных: {str(e)}")


@admin_document.delete("/table/{table_name}")
async def delete_table(table_name: str, current_user: UserResponse = Depends(get_current_user)) -> StatusResponseModel:
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    try:
        inspector = inspect(db.session.get_bind())

        if not inspector.has_table(table_name):
            raise HTTPException(status_code=404, detail=f"Таблица {table_name} не найдена")
        

        table_obj = table(table_name, literal_column('*'))
        
        stmt = text(f'DROP TABLE IF EXISTS "{table_name}"')
        db.session.execute(stmt)

        # Удаляем шаблон
        template = db.session.query(Template).filter(Template.name == table_name).first()
        if template:
            db.session.delete(template)

        db.session.commit()

        return StatusResponseModel(
            status="Success",
            message=f"Таблица {table_name} успешно удалена",
            ru=f"Таблица {table_name} успешно удалена"
        )

    except Exception as e:
        db.session.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении таблицы: {str(e)}")