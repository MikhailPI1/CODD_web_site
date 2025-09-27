import io
import os
import uuid
import json
from typing import List, Optional
from datetime import datetime

import pandas as pd
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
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
    is_public: bool = Form(False, description="Публичный доступ"),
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
    file_path = os.path.join(upload_dir, file.filename)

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
                "fields_db": t.fields_db,
                "field_types": t.field_types,
                "fields_natural": t.fields_natural,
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
        if current_user.role.value != "admin":
            raise HTTPException(status_code=403, detail="Нет прав для изменения этих данных")

        registry.is_public = is_public
        registry.updated_by_id = current_user.id
        registry.updated_at = datetime.now()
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
        )

        return StatusResponseModel(
            status="Success",
            message=f"Template '{template_name}' created successfully",
            ru=f"Шаблон '{template_name}' успешно создан",
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании шаблона: {str(e)}")


@admin_document.get("/registry/{registry_id}/export")
def export_registry_data(
    registry_id: int,
    format: str = Query(..., description="Формат экспорта: csv, excel"),
    current_user: UserResponse = Depends(get_current_user),
):
    """Экспорт данных из таблицы"""

    if format not in ["csv", "excel"]:
        raise HTTPException(status_code=400, detail="Поддерживаемые форматы: csv, excel")

    try:
        service = StatsDBService(db.session)
        data = service.get_table_data(
            registry_id=registry_id,
            limit=10**6,
            offset=0,
            user_id=current_user.id
        )

        df = pd.DataFrame(data["data"])

        if format == "csv":
            stream = io.StringIO()
            df.to_csv(stream, index=False)
            response = StreamingResponse(
                io.BytesIO(stream.getvalue().encode("utf-8")),
                media_type="text/csv",
            )
            response.headers["Content-Disposition"] = f"attachment; filename={data['display_name']}.csv"
            return response

        if format == "excel":
            stream = io.BytesIO()
            with pd.ExcelWriter(stream, engine="xlsxwriter") as writer:
                df.to_excel(writer, index=False, sheet_name="data")
            stream.seek(0)
            response = StreamingResponse(
                stream,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            response.headers["Content-Disposition"] = f"attachment; filename={data['display_name']}.xlsx"
            return response

    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при экспорте: {str(e)}")

@admin_document.get("/registry/{registry_id}/statistics")
def get_registry_statistics(registry_id: int, current_user: UserResponse = Depends(get_current_user)):
    """Получить статистику по таблице"""

    try:
        service = StatsDBService(db.session)

        data = service.get_table_data(
            registry_id=registry_id,
            limit=10000,
            offset=0,
            user_id=current_user.id
        )

        df = pd.DataFrame(data["data"])

        if df.empty:
            return {
                "registry_id": registry_id,
                "display_name": data["display_name"],
                "statistics": {"message": "No data available"},
            }

        stats = {"total_records": len(df), "fields_count": len(df.columns), "fields": []}

        for column in df.columns:
            field_stats = {
                "name": column,
                "type": str(df[column].dtype),
                "null_count": int(df[column].isnull().sum()),
                "unique_count": int(df[column].nunique()),
            }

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

@admin_document.post("/analytics/pivot")
async def create_pivot_analysis(
    # Источники данных
    registry_ids: Optional[List[int]] = Form(None, description="ID таблиц из БД (должны иметь одинаковый template)"),
    files: Optional[List[UploadFile]] = File(None, description="Файлы для анализа (CSV/XLSX)"),
    
    # Маппинг файлов
    file_mappings: Optional[str] = Form(None, description="JSON с маппингом полей файлов"),
    
    # Конфигурация pivot table
    x_axis: str = Form(..., description="Поле для оси X (колонки)"),
    y_axis: str = Form(..., description="Поле для оси Y (строки)"),
    metrics: str = Form(..., description="JSON массив метрик для агрегации"),
    show_totals: bool = Form(True, description="Показывать итоги"),
    
    current_user: UserResponse = Depends(get_current_user),
):
    """Создание сводной таблицы из множественных источников данных"""
    
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")
    
    if not registry_ids and not files:
        raise HTTPException(status_code=400, detail="Необходимо указать хотя бы один источник данных")
    
    temp_files = []
    
    try:
        # Парсим входные параметры
        metrics_list = json.loads(metrics)
        file_mappings_dict = json.loads(file_mappings) if file_mappings else {}
        
        service = StatsDBService(db.session)
        all_dataframes = []
        
        # 1. Обрабатываем данные из БД
        if registry_ids:
            # Проверяем что все таблицы имеют один template
            registries = []
            template_id = None
            
            for registry_id in registry_ids:
                registry = StatsDBRegistry.get(registry_id, session=db.session)
                registries.append(registry)
                
                if template_id is None:
                    template_id = registry.template_id
                elif template_id != registry.template_id:
                    raise HTTPException(
                        status_code=400, 
                        detail="Все таблицы БД должны использовать одинаковый template"
                    )
            
            # Получаем данные из каждой таблицы
            for registry in registries:
                data = service.get_table_data(
                    registry_id=registry.id,
                    limit=100000,
                    offset=0,
                    user_id=current_user.id
                )
                
                df = pd.DataFrame(data["data"])
                if not df.empty:
                    # Добавляем информацию об источнике
                    df['_source'] = f"DB_{registry.display_name or registry.db_name}"
                    df['_source_type'] = 'database'
                    all_dataframes.append(df)
        
        # 2. Обрабатываем файлы
        if files:
            upload_dir = os.path.join(settings.UPLOAD_DIR, "temp_analytics")
            os.makedirs(upload_dir, exist_ok=True)
            
            for file_index, file in enumerate(files):
                # Проверка типа файла
                if not file.filename or not file.filename.lower().endswith(('.csv', '.xlsx', '.xls')):
                    raise HTTPException(
                        status_code=400, 
                        detail=f"Недопустимый тип файла {file.filename}. Разрешены: CSV, XLSX, XLS"
                    )
                
                # Сохраняем временный файл
                file_extension = os.path.splitext(file.filename)[1]
                temp_filename = f"temp_analytics_{uuid.uuid4()}{file_extension}"
                file_path = os.path.join(upload_dir, temp_filename)
                
                contents = await file.read()
                with open(file_path, "wb") as f:
                    f.write(contents)
                
                temp_files.append(file_path)
                
                # Читаем данные из файла
                try:
                    if file.filename.lower().endswith('.csv'):
                        df = pd.read_csv(file_path)
                    else:
                        df = pd.read_excel(file_path)
                    
                    if df.empty:
                        continue
                    
                    # Применяем маппинг если есть
                    file_mapping = file_mappings_dict.get(str(file_index), {})
                    if file_mapping:
                        # Переименовываем колонки согласно маппингу
                        df.rename(columns=file_mapping, inplace=True)
                    
                    # Добавляем информацию об источнике
                    df['_source'] = f"FILE_{file.filename}"
                    df['_source_type'] = 'file'
                    all_dataframes.append(df)
                    
                except Exception as e:
                    raise HTTPException(
                        status_code=400, 
                        detail=f"Ошибка при чтении файла {file.filename}: {str(e)}"
                    )
        
        if not all_dataframes:
            raise HTTPException(status_code=400, detail="Не удалось загрузить данные ни из одного источника")
        
        # 3. Объединяем все данные
        combined_df = pd.concat(all_dataframes, ignore_index=True, sort=False)
        
        # 4. Проверяем наличие необходимых колонок
        required_columns = [x_axis, y_axis] + metrics_list
        missing_columns = [col for col in required_columns if col not in combined_df.columns]
        
        if missing_columns:
            available_columns = [col for col in combined_df.columns if not col.startswith('_')]
            raise HTTPException(
                status_code=400,
                detail=f"Отсутствующие колонки: {missing_columns}. Доступные колонки: {available_columns}"
            )
        
        # 5. Создаем pivot table
        try:
            pivot_result = pd.pivot_table(
                combined_df,
                values=metrics_list,
                index=y_axis,
                columns=x_axis,
                aggfunc='mean',  # используем среднее значение
                fill_value=0,
                margins=show_totals,
                margins_name='Total'
            )
            
            # Если одна метрика, убираем лишний уровень в колонках
            if len(metrics_list) == 1:
                pivot_result.columns.name = x_axis
                pivot_data = pivot_result.to_dict(orient='index')
            else:
                # Для множественных метрик создаем более сложную структуру
                pivot_data = {}
                for index in pivot_result.index:
                    row_data = {}
                    for metric in metrics_list:
                        for col in pivot_result.columns.levels[1]:  # x_axis values
                            key = f"{col}_{metric}" if len(metrics_list) > 1 else col
                            try:
                                row_data[key] = float(pivot_result.loc[index, (metric, col)])
                            except (KeyError, TypeError):
                                row_data[key] = 0.0
                    pivot_data[index] = row_data
            
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Ошибка при создании pivot table: {str(e)}"
            )
        
        # 6. Подготавливаем метаданные
        available_columns = [col for col in combined_df.columns if not col.startswith('_')]
        unique_sources = combined_df['_source'].unique().tolist()
        
        # 7. Статистика
        stats = {
            "total_records": len(combined_df),
            "unique_x_values": combined_df[x_axis].nunique(),
            "unique_y_values": combined_df[y_axis].nunique(),
            "sources_count": len(unique_sources),
            "metrics_aggregated": metrics_list,
        }
        
        return {
            "pivot_table": {
                "data": pivot_data,
                "x_axis": x_axis,
                "y_axis": y_axis,
                "metrics": metrics_list,
                "has_totals": show_totals
            },
            "metadata": {
                "available_columns": available_columns,
                "data_sources": unique_sources,
                "statistics": stats
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании аналитики: {str(e)}")
    
    finally:
        # Очищаем временные файлы
        for temp_file in temp_files:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            except Exception:
                pass


@admin_document.get("/analytics/preview-columns")
async def preview_file_columns(
    files: List[UploadFile] = File(..., description="Файлы для предпросмотра колонок"),
    current_user: UserResponse = Depends(get_current_user),
):
    """Предварительный просмотр колонок в файлах для настройки маппинга"""
    
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")
    
    temp_files = []
    
    try:
        upload_dir = os.path.join(settings.UPLOAD_DIR, "temp_preview")
        os.makedirs(upload_dir, exist_ok=True)
        
        files_info = []
        
        for file_index, file in enumerate(files):
            if not file.filename or not file.filename.lower().endswith(('.csv', '.xlsx', '.xls')):
                continue
                
            # Сохраняем временный файл
            file_extension = os.path.splitext(file.filename)[1]
            temp_filename = f"temp_preview_{uuid.uuid4()}{file_extension}"
            file_path = os.path.join(upload_dir, temp_filename)
            
            contents = await file.read()
            with open(file_path, "wb") as f:
                f.write(contents)
            
            temp_files.append(file_path)
            
            try:
                # Читаем только первые несколько строк
                if file.filename.lower().endswith('.csv'):
                    df = pd.read_csv(file_path, nrows=5)
                else:
                    df = pd.read_excel(file_path, nrows=5)
                
                files_info.append({
                    "file_index": file_index,
                    "filename": file.filename,
                    "columns": df.columns.tolist(),
                    "sample_data": df.head(3).to_dict(orient='records'),
                    "data_types": df.dtypes.astype(str).to_dict()
                })
                
            except Exception as e:
                files_info.append({
                    "file_index": file_index,
                    "filename": file.filename,
                    "error": f"Не удалось прочитать файл: {str(e)}"
                })
        
        return {"files_info": files_info}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при предпросмотре: {str(e)}")
    
    finally:
        # Очищаем временные файлы
        for temp_file in temp_files:
            try:
                if os.path.exists(temp_file):
                    os.remove(temp_file)
            except Exception:
                pass


@admin_document.get("/analytics/available-templates")
async def get_available_templates_for_analytics(
    current_user: UserResponse = Depends(get_current_user),
):
    """Получить список доступных templates для выбора совместимых таблиц БД"""
    
    if current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Доступ запрещен")
    
    try:
        # Получаем все templates
        templates = Template.query(session=db.session).all()
        
        templates_info = []
        for template in templates:
            # Находим все таблицы использующие этот template
            registries = (
                StatsDBRegistry.query(session=db.session)
                .filter(StatsDBRegistry.template_id == template.id)
                .all()
            )
            
            if registries:  # Показываем только templates которые используются
                templates_info.append({
                    "template_id": template.id,
                    "template_name": template.template_name,
                    "description": template.description,
                    "fields_natural": template.fields_natural,
                    "fields_db": list(template.fields_db.keys()),
                    "available_registries": [
                        {
                            "registry_id": reg.id,
                            "display_name": reg.display_name or reg.db_name,
                            "is_public": reg.is_public
                        }
                        for reg in registries
                    ]
                })
        
        return {"templates": templates_info}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении templates: {str(e)}")



# ДОБАВИТЬ ОБРАБОТКУ МАППИНГОВ С ФРОНТА 