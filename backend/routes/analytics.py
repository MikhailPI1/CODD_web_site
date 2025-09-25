from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi_sqlalchemy import db
from typing import Optional, List
import pandas as pd

from backend.models.stats_db.stats_db_models import StatsDBService
from backend.schemas.models import UserResponse
from backend.utils.auth import get_current_user
from backend.utils.analytics import compare_datasets


analytics = APIRouter(prefix="/analytics", tags=["analytics"])


@analytics.get("/public/registries")
def get_public_registries():
    """Получить список публичных таблиц данных"""
    service = StatsDBService(db.session)
    
    registries = service.get_available_registries(
        user_id=None,
        include_private=False
    )
    
    return {"registries": registries}


@analytics.get("/registries")
def get_user_accessible_registries(current_user: UserResponse = Depends(get_current_user)):
    """Получить список доступных пользователю таблиц данных"""
    service = StatsDBService(db.session)
    
    registries = service.get_available_registries(
        user_id=current_user.id,
        include_private=False
    )
    
    return {"registries": registries}


@analytics.get("/registry/{registry_id}/data")
def get_registry_data(
    registry_id: int,
    limit: int = Query(1000, description="Количество записей"),
    offset: int = Query(0, description="Смещение"),
    current_user: Optional[UserResponse] = Depends(get_current_user)
):
    """Получить данные из таблицы для аналитики"""
    
    try:
        service = StatsDBService(db.session)
        
        data = service.get_table_data(
            registry_id=registry_id,
            limit=limit,
            offset=offset,
            user_id=current_user.id if current_user else None
        )
        
        return data
        
    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении данных: {str(e)}")


@analytics.get("/registry/{registry_id}/export")
def export_registry_data(
    registry_id: int,
    format: str = Query("json", description="Формат экспорта: json, csv"),
    current_user: Optional[UserResponse] = Depends(get_current_user)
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
            user_id=current_user.id if current_user else None
        )
        
        if format == "csv":
            # Преобразуем в DataFrame и возвращаем CSV
            df = pd.DataFrame(data["data"])
            
            from fastapi.responses import StreamingResponse
            import io
            
            stream = io.StringIO()
            df.to_csv(stream, index=False)
            response = StreamingResponse(
                io.BytesIO(stream.getvalue().encode()),
                media_type="text/csv"
            )
            response.headers["Content-Disposition"] = f"attachment; filename={data['display_name']}.csv"
            return response
        
        return data
        
    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при экспорте: {str(e)}")


@analytics.post("/compare")
def compare_registries(
    registry_ids: List[int] = Query(..., description="ID таблиц для сравнения"),
    keys: List[str] = Query(..., description="Поля для объединения"),
    metrics: List[str] = Query(..., description="Метрики для сравнения"),
    current_user: Optional[UserResponse] = Depends(get_current_user)
):
    """Сравнение данных из нескольких таблиц"""
    
    if len(registry_ids) != 2:
        raise HTTPException(status_code=400, detail="Для сравнения нужно указать ровно 2 таблицы")
    
    try:
        service = StatsDBService(db.session)
        
        # Получаем данные из обеих таблиц
        data1 = service.get_table_data(
            registry_id=registry_ids[0],
            limit=10000,
            offset=0,
            user_id=current_user.id if current_user else None
        )
        
        data2 = service.get_table_data(
            registry_id=registry_ids[1],
            limit=10000,
            offset=0,
            user_id=current_user.id if current_user else None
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
                "records_compared": len(result_df)
            },
            "data": result_df.to_dict(orient="records")
        }
        
    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к одной из таблиц")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при сравнении: {str(e)}")


@analytics.get("/registry/{registry_id}/statistics")
def get_registry_statistics(
    registry_id: int,
    current_user: Optional[UserResponse] = Depends(get_current_user)
):
    """Получить статистику по таблице"""
    
    try:
        service = StatsDBService(db.session)
        
        # Получаем базовую информацию
        data = service.get_table_data(
            registry_id=registry_id,
            limit=10000,  # Для статистики берем больше данных
            offset=0,
            user_id=current_user.id if current_user else None
        )
        
        # Преобразуем в DataFrame для анализа
        df = pd.DataFrame(data["data"])
        
        if df.empty:
            return {
                "registry_id": registry_id,
                "display_name": data["display_name"],
                "statistics": {"message": "No data available"}
            }
        
        # Базовая статистика
        stats = {
            "total_records": len(df),
            "fields_count": len(df.columns),
            "fields": []
        }
        
        # Статистика по полям
        for column in df.columns:
            field_stats = {
                "name": column,
                "type": str(df[column].dtype),
                "null_count": int(df[column].isnull().sum()),
                "unique_count": int(df[column].nunique())
            }
            
            # Числовая статистика
            if df[column].dtype in ['int64', 'float64']:
                field_stats.update({
                    "min": float(df[column].min()) if not df[column].empty else None,
                    "max": float(df[column].max()) if not df[column].empty else None,
                    "mean": float(df[column].mean()) if not df[column].empty else None,
                    "std": float(df[column].std()) if not df[column].empty else None
                })
            
            stats["fields"].append(field_stats)
        
        return {
            "registry_id": registry_id,
            "display_name": data["display_name"],
            "statistics": stats
        }
        
    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при получении статистики: {str(e)}")


@analytics.get("/registry/{registry_id}/trends")
def get_data_trends(
    registry_id: int,
    date_field: str = Query(..., description="Поле с датой"),
    value_fields: List[str] = Query(..., description="Поля для анализа трендов"),
    period: str = Query("month", description="Период агрегации: day, week, month"),
    current_user: Optional[UserResponse] = Depends(get_current_user)
):
    """Анализ трендов во времени"""
    
    try:
        service = StatsDBService(db.session)
        
        data = service.get_table_data(
            registry_id=registry_id,
            limit=10000,
            offset=0,
            user_id=current_user.id if current_user else None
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
                "data_points": len(trend_data)
            },
            "trends": trend_data.to_dict(orient="records")
        }
        
    except PermissionError:
        raise HTTPException(status_code=403, detail="Нет доступа к этим данным")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при анализе трендов: {str(e)}")