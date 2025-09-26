import datetime
import io
import os
import uuid
from typing import List, Optional

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi_sqlalchemy import db

from backend.models.stats_db.stats_db_models import StatsDBRegistry
from backend.models.stats_db.stats_db_service import StatsDBService
from backend.models.template.template_models import Template
from backend.schemas.base import StatusResponseModel
from backend.schemas.models import UserResponse
from backend.settings import get_settings
from backend.utils.analytics import compare_datasets
from backend.utils.auth import get_current_user


settings = get_settings()
admin_document = APIRouter(prefix="/admin/data", tags=["admin-data"])


@admin_document.post("/process-file", response_model=StatusResponseModel)
async def process_data_file(
    file: UploadFile = File(..., description="CSV или XLSX файл для обработки"),
    table_name: Optional[str] = Form(None, description="Кастомное название таблицы"),
    display_name: Optional[str] = Form(None, description="Отображаемое название"),
    description: Optional[str] = Form(None, description="Описание данных"),
    is_public: bool = Form(False, description="Публичный доступ"),
    check_duplicates: bool = Form(True, description="Проверять дубликаты"),
    current_user: UserResponse = Depends(get_current_user),
) -> StatusResponseModel:
    """Загрузка и обработка CSV/XLSX файлов (только для админов)"""

    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен. Требуются права администратора")

    # Проверка типа файла
    if not file.filename or not file.filename.lower().endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Недопустимый тип файла. Разрешены: CSV, XLSX, XLS")

    # Сохранение файла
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
        # Обрабатываем файл через новый сервис
        service = StatsDBService(db.session)

        template, registry, inserted_count = service.process_file(
            file_path=file_path,
            created_by_id=current_user.id,
            custom_table_name=table_name,
            custom_display_name=display_name or file.filename,
            is_public=is_public,
            description=description,
            check_duplicates=check_duplicates,
        )

        return StatusResponseModel(
            status="Success",
            message=f"File processed successfully. Table: {registry.db_name}, Records: {inserted_count}",
            ru=f"Файл успешно обработан. Таблица: {registry.display_name}, Записей: {inserted_count}",
        )

    except Exception as e:
        # Удаляем временный файл в случае ошибки
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Ошибка при обработке файла: {str(e)}")


@admin_document.post("/add-data/{registry_id}", response_model=StatusResponseModel)
async def add_data_to_existing_table(
    registry_id: int,
    file: UploadFile = File(..., description="CSV или XLSX файл с дополнительными данными"),
    check_duplicates: bool = Form(True, description="Проверять дубликаты"),
    current_user: UserResponse = Depends(get_current_user),
) -> StatusResponseModel:
    """Добавление данных к существующей таблице"""

    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    # Проверка типа файла
    if not file.filename or not file.filename.lower().endswith(('.csv', '.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Недопустимый тип файла. Разрешены: CSV, XLSX, XLS")

    # Сохранение файла
    upload_dir = os.path.join(settings.UPLOAD_DIR, "admin_data")
    os.makedirs(upload_dir, exist_ok=True)

    file_extension = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(upload_dir, unique_filename)

    contents = await file.read()
    with open(file_path, "wb") as f:
        f.write(contents)

    try:
        service = StatsDBService(db.session)

        inserted_count = service.add_data_to_existing_table(
            registry_id=registry_id,
            file_path=file_path,
            updated_by_id=current_user.id,
            check_duplicates=check_duplicates,
        )

        return StatusResponseModel(
            status="Success",
            message=f"Data added successfully. New records: {inserted_count}",
            ru=f"Данные успешно добавлены. Новых записей: {inserted_count}",
        )

    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=f"Ошибка при добавлении данных: {str(e)}")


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
                "template_name": t.template_name,
                "description": t.description or "",
                "fields_db": t.fields_db,
                "field_types": t.field_types,
                "fields_natural": t.fields_natural,
                "is_system": t.is_system,
            }
            for t in templates
        ]
    }


@admin_document.get("/registries/public")
def get_public_registries():
    """Получить список публичных таблиц данных"""
    service = StatsDBService(db.session)

    registries = service.get_available_registries(user_id=None, include_private=False)

    return {"registries": registries}


@admin_document.get("/registries")
async def get_data_registries(
    include_private: bool = Query(True, description="Включить приватные таблицы"),
    current_user: UserResponse = Depends(get_current_user),
):
    """Получить список всех таблиц данных в реестре"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    service = StatsDBService(db.session)

    registries = service.get_available_registries(user_id=current_user.id, include_private=include_private)

    return {"registries": registries}


@admin_document.get("/registry/{registry_id}/data")
async def get_registry_data(
    registry_id: int,
    limit: int = Query(100, description="Количество записей"),
    offset: int = Query(0, description="Смещение"),
    current_user: UserResponse = Depends(get_current_user),
):
    """Получить данные из конкретной таблицы реестра"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    try:
        service = StatsDBService(db.session)

        data = service.get_table_data(registry_id=registry_id, limit=limit, offset=offset, user_id=current_user.id)

        return data

    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении данных: {str(e)}")


@admin_document.delete("/registry/{registry_id}")
async def delete_registry_and_data(
    registry_id: int, current_user: UserResponse = Depends(get_current_user)
) -> StatusResponseModel:
    """Удалить таблицу данных и запись из реестра"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    try:
        service = StatsDBService(db.session)
        success = service.delete_registry_and_data(registry_id=registry_id, user_id=current_user.id)

        if success:
            return StatusResponseModel(
                status="Success",
                message=f"Registry {registry_id} and data successfully deleted",
                ru=f"Реестр {registry_id} и данные успешно удалены",
            )
        else:
            raise HTTPException(status_code=500, detail="Ошибка при удалении данных")

    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет прав для удаления этих данных")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении: {str(e)}")


@admin_document.put("/registry/{registry_id}/visibility")
async def toggle_registry_visibility(
    registry_id: int,
    is_public: bool = Form(..., description="Публичный доступ"),
    current_user: UserResponse = Depends(get_current_user),
) -> StatusResponseModel:
    """Изменить видимость таблицы данных"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    try:
        registry = StatsDBRegistry.get(registry_id, session=db.session)

        # Проверяем права (только создатель или админ)
        if registry.created_by_id != current_user.id and current_user.role.value != "admin":
            raise HTTPException(status_code=403, detail="Нет прав для изменения этих данных")

        registry.is_public = is_public
        registry.updated_by_id = current_user.id
        registry.updated_at = datetime.utcnow()
        db.session.commit()

        return StatusResponseModel(
            status="Success",
            message=f"Registry visibility updated to {'public' if is_public else 'private'}",
            ru=f"Видимость реестра изменена на {'публичную' if is_public else 'приватную'}",
        )

    except Exception as e:
        db.session.rollback()
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении: {str(e)}")


# Дополнительные роуты для работы с шаблонами
@admin_document.post("/template", response_model=StatusResponseModel)
async def create_custom_template(
    template_name: str = Form(..., description="Название шаблона"),
    description: str = Form(None, description="Описание шаблона"),
    fields_db: str = Form(..., description="JSON со схемой полей БД"),
    field_types: str = Form(..., description="JSON с типами полей"),
    fields_natural: str = Form(..., description="JSON с читаемыми названиями"),
    current_user: UserResponse = Depends(get_current_user),
) -> StatusResponseModel:
    """Создание пользовательского шаблона"""
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")

    try:
        import json

        fields_db_dict = json.loads(fields_db)
        field_types_list = json.loads(field_types)
        fields_natural_list = json.loads(fields_natural)

        service = StatsDBService(db.session)
        template = service.dynamic_service.create_template(
            template_name=template_name,
            fields_db=fields_db_dict,
            field_types=field_types_list,
            fields_natural=fields_natural_list,
            description=description,
        )

        return StatusResponseModel(
            status="Success",
            message=f"Template '{template_name}' created successfully",
            ru=f"Шаблон '{template_name}' успешно создан",
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании шаблона: {str(e)}")


@admin_document.get("/registries")
def get_user_accessible_registries(current_user: UserResponse = Depends(get_current_user)):
    """Получить список доступных пользователю таблиц данных"""
    service = StatsDBService(db.session)

    registries = service.get_available_registries(user_id=current_user.id, include_private=False)

    return {"registries": registries}


@admin_document.get("/registry/{registry_id}/export")
def export_registry_data(
    registry_id: int,
    format: str = Query("json", description="Формат экспорта: json, csv"),
    current_user: UserResponse = Depends(get_current_user),
):
    """Экспорт данных из таблицы"""

    if format not in ["json", "csv"]:
        raise HTTPException(status_code=400, detail="Поддерживаемые форматы: json, csv")

    try:
        service = StatsDBService(db.session)

        # Получаем все данные без лимита
        data = service.get_table_data(
            registry_id=registry_id,
            limit=100000,  # Большой лимит для экспорта
            offset=0,
            user_id=current_user.id if current_user else None,
        )

        if format == "csv":
            # Преобразуем в DataFrame и возвращаем CSV
            df = pd.DataFrame(data["data"])

            stream = io.StringIO()
            df.to_csv(stream, index=False)
            response = StreamingResponse(io.BytesIO(stream.getvalue().encode()), media_type="text/csv")
            response.headers["Content-Disposition"] = f"attachment; filename={data['display_name']}.csv"
            return response

        return data

    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при экспорте: {str(e)}")


@admin_document.post("/compare")
def compare_registries(
    registry_ids: List[int] = Query(..., description="ID таблиц для сравнения"),
    keys: List[str] = Query(..., description="Поля для объединения"),
    metrics: List[str] = Query(..., description="Метрики для сравнения"),
    current_user: UserResponse = Depends(get_current_user),
):
    """Сравнение данных из нескольких таблиц"""

    if len(registry_ids) != 2:
        raise HTTPException(status_code=400, detail="Для сравнения нужно указать ровно 2 таблицы")

    try:
        service = StatsDBService(db.session)

        # Получаем данные из обеих таблиц
        data1 = service.get_table_data(
            registry_id=registry_ids[0], limit=10000, offset=0, user_id=current_user.id if current_user else None
        )

        data2 = service.get_table_data(
            registry_id=registry_ids[1], limit=10000, offset=0, user_id=current_user.id if current_user else None
        )

        # Преобразуем в DataFrame
        df1 = pd.DataFrame(data1["data"])
        df2 = pd.DataFrame(data2["data"])

        # Сравниваем данные
        result_df = compare_datasets(df1, df2, keys, metrics)

        return {
            "comparison_info": {
                "table1": data1["display_name"],
                "table2": data2["display_name"],
                "keys": keys,
                "metrics": metrics,
                "records_compared": len(result_df),
            },
            "data": result_df.to_dict(orient="records"),
        }

    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к одной из таблиц")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при сравнении: {str(e)}")


@admin_document.get("/registry/{registry_id}/statistics")
def get_registry_statistics(registry_id: int, current_user: Optional[UserResponse] = Depends(get_current_user)):
    """Получить статистику по таблице"""

    try:
        service = StatsDBService(db.session)

        # Получаем базовую информацию
        data = service.get_table_data(
            registry_id=registry_id,
            limit=10000,  # Для статистики берем больше данных
            offset=0,
            user_id=current_user.id if current_user else None,
        )

        # Преобразуем в DataFrame для анализа
        df = pd.DataFrame(data["data"])

        if df.empty:
            return {
                "registry_id": registry_id,
                "display_name": data["display_name"],
                "statistics": {"message": "No data available"},
            }

        # Базовая статистика
        stats = {"total_records": len(df), "fields_count": len(df.columns), "fields": []}

        # Статистика по полям
        for column in df.columns:
            field_stats = {
                "name": column,
                "type": str(df[column].dtype),
                "null_count": int(df[column].isnull().sum()),
                "unique_count": int(df[column].nunique()),
            }

            # Числовая статистика
            if df[column].dtype in ['int64', 'float64']:
                field_stats.update(
                    {
                        "min": float(df[column].min()) if not df[column].empty else None,
                        "max": float(df[column].max()) if not df[column].empty else None,
                        "mean": float(df[column].mean()) if not df[column].empty else None,
                        "std": float(df[column].std()) if not df[column].empty else None,
                    }
                )

            stats["fields"].append(field_stats)

        return {"registry_id": registry_id, "display_name": data["display_name"], "statistics": stats}

    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении статистики: {str(e)}")


@admin_document.get("/registry/{registry_id}/trends")
def get_data_trends(
    registry_id: int,
    date_field: str = Query(..., description="Поле с датой"),
    value_fields: List[str] = Query(..., description="Поля для анализа трендов"),
    period: str = Query("month", description="Период агрегации: day, week, month"),
    current_user: UserResponse = Depends(get_current_user),
):
    """Анализ трендов во времени"""

    try:
        service = StatsDBService(db.session)

        data = service.get_table_data(
            registry_id=registry_id, limit=10000, offset=0, user_id=current_user.id if current_user else None
        )

        df = pd.DataFrame(data["data"])

        if df.empty or date_field not in df.columns:
            raise HTTPException(status_code=400, detail="Нет данных или указанное поле даты не найдено")

        # Преобразуем дату
        df[date_field] = pd.to_datetime(df[date_field])

        # Группируем по периоду
        if period == "day":
            df['period'] = df[date_field].dt.date
        elif period == "week":
            df['period'] = df[date_field].dt.to_period('W')
        elif period == "month":
            df['period'] = df[date_field].dt.to_period('M')
        else:
            raise HTTPException(status_code=400, detail="Неподдерживаемый период")

        # Агрегируем данные
        agg_dict = {}
        for field in value_fields:
            if field in df.columns:
                if df[field].dtype in ['int64', 'float64']:
                    agg_dict[field] = 'sum'
                else:
                    agg_dict[field] = 'count'

        if not agg_dict:
            raise HTTPException(status_code=400, detail="Не найдено полей для агрегации")

        trend_data = df.groupby('period').agg(agg_dict).reset_index()
        trend_data['period'] = trend_data['period'].astype(str)

        return {
            "registry_id": registry_id,
            "display_name": data["display_name"],
            "trend_analysis": {
                "date_field": date_field,
                "value_fields": value_fields,
                "period": period,
                "data_points": len(trend_data),
            },
            "trends": trend_data.to_dict(orient="records"),
        }

    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при анализе трендов: {str(e)}")
