import os
import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
from typing import Tuple, Optional

from backend.models.template.template_models import Template
from backend.models.db import StatsDBRegistry, User
from backend.models.template.dynamic_table_service import DynamicTableService


class StatsDBService:
    """Главный сервис для работы со статистическими данными"""
    
    def __init__(self, session: Session):
        self.session = session
        self.dynamic_service = DynamicTableService(session)
    
    def process_file(
        self,
        file_path: str,
        created_by_id: int,
        custom_table_name: str = None,
        custom_display_name: str = None,
        is_public: bool = False,
        description: str = None,
        check_duplicates: bool = True
    ) -> Tuple[Template, StatsDBRegistry, int]:
        """
        Главный метод для обработки файлов:
        1. Анализирует структуру файла
        2. Ищет или создает подходящий шаблон  
        3. Создает запись в реестре
        4. Создает таблицу в БД
        5. Загружает данные
        """
        
        # 1. Анализируем структуру файла
        fields_db, field_types, fields_natural = self.dynamic_service.analyze_file_structure(file_path)
        
        # 2. Ищем подходящий шаблон
        template = self.dynamic_service.find_matching_template(fields_db, field_types)
        
        if not template:
            # Создаем новый шаблон
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            template_name = custom_table_name or f"template_{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            template_name = self._clean_name(template_name)
            
            template = self.dynamic_service.create_template(
                template_name=template_name,
                fields_db=fields_db,
                field_types=field_types,
                fields_natural=fields_natural,
                description=description
            )
        
        # 3. Генерируем имя таблицы данных
        if custom_table_name:
            table_name = self._clean_name(custom_table_name)
        else:
            base_name = os.path.splitext(os.path.basename(file_path))[0]
            table_name = f"data_{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            table_name = self._clean_name(table_name)
        
        # 4. Создаем запись в реестре
        registry = StatsDBRegistry.create(
            session=self.session,
            db_name=table_name,
            template_id=template.id,
            display_name=custom_display_name or template.template_name,
            description=description,
            created_by_id=created_by_id,
            is_public=is_public,
            source_info={
                "original_file": os.path.basename(file_path),
                "upload_date": datetime.utcnow().isoformat(),
                "file_size": os.path.getsize(file_path) if os.path.exists(file_path) else 0
            }
        )
        self.session.commit()
        
        # 5. Создаем динамическую таблицу
        model_class = self.dynamic_service.create_dynamic_table(table_name, template)
        
        # 6. Загружаем данные
        inserted_count = self.dynamic_service.load_data_to_table(
            file_path, model_class, template, check_duplicates
        )
        
        # 7. Обновляем статистику в реестре
        registry.records_count = inserted_count
        registry.last_data_update = datetime.utcnow()
        self.session.commit()
        
        return template, registry, inserted_count
    
    def add_data_to_existing_table(
        self,
        registry_id: int,
        file_path: str,
        updated_by_id: int,
        check_duplicates: bool = True
    ) -> int:
        """Добавляет данные к существующей таблице"""
        
        registry = StatsDBRegistry.get(registry_id, session=self.session)
        template = registry.template
        
        # Получаем модель данных
        model_class = self.dynamic_service.get_model_class(registry.db_name, template)
        
        # Загружаем данные
        inserted_count = self.dynamic_service.load_data_to_table(
            file_path, model_class, template, check_duplicates
        )
        
        # Обновляем реестр
        registry.updated_by_id = updated_by_id
        registry.updated_at = datetime.utcnow()
        registry.last_data_update = datetime.utcnow()
        registry.update_records_count(self.session)
        
        return inserted_count
    
    def get_table_data(
        self, 
        registry_id: int, 
        limit: int = 1000, 
        offset: int = 0,
        user_id: int = None
    ) -> dict:
        """Получает данные из таблицы с проверкой прав доступа"""
        
        registry = StatsDBRegistry.get(registry_id, session=self.session)
        
        # Проверяем права доступа
        if not registry.is_public and registry.created_by_id != user_id:
            # Можно добавить проверку на админа
            user = User.get(user_id, session=self.session) if user_id else None
            if not user or user.role.value != "admin":
                raise PermissionError("No access to this data")
        
        # Получаем данные
        model_class = registry.get_data_model_class()
        query = self.session.query(model_class).offset(offset).limit(limit)
        records = query.all()
        
        # Преобразуем в словари
        data = []
        for record in records:
            row_data = {}
            for field_name, natural_name in zip(registry.template.fields_db.keys(), registry.template.fields_natural):
                row_data[natural_name] = getattr(record, field_name, None)
            data.append(row_data)
        
        return {
            "registry_id": registry_id,
            "display_name": registry.display_name,
            "total_records": registry.records_count,
            "returned_records": len(data),
            "offset": offset,
            "limit": limit,
            "fields": registry.template.fields_natural,
            "data": data
        }
    
    def delete_registry_and_data(self, registry_id: int, user_id: int) -> bool:
        """Удаляет запись из реестра и таблицу данных"""
        
        registry = StatsDBRegistry.get(registry_id, session=self.session)
        
        # Проверяем права (только создатель или админ)
        user = User.get(user_id, session=self.session)
        if registry.created_by_id != user_id and user.role.value != "admin":
            raise PermissionError("No permission to delete this data")
        
        # Удаляем таблицу
        success = self.dynamic_service.drop_table(registry.db_name)
        
        if success:
            # Удаляем из реестра
            self.session.delete(registry)
            self.session.commit()
            return True
        
        return False
    
    def get_available_registries(self, user_id: int = None, include_private: bool = False) -> list:
        """Получает список доступных таблиц данных"""
        
        query = StatsDBRegistry.query(session=self.session).filter(StatsDBRegistry.is_active == True)
        
        if not include_private:
            if user_id:
                # Показываем публичные + свои
                query = query.filter(
                    (StatsDBRegistry.is_public == True) | 
                    (StatsDBRegistry.created_by_id == user_id)
                )
            else:
                # Только публичные
                query = query.filter(StatsDBRegistry.is_public == True)
        
        registries = query.all()
        
        result = []
        for registry in registries:
            result.append({
                "id": registry.id,
                "display_name": registry.display_name,
                "description": registry.description,
                "records_count": registry.records_count,
                "created_at": registry.created_at,
                "last_data_update": registry.last_data_update,
                "is_public": registry.is_public,
                "template_name": registry.template.template_name,
                "fields": registry.template.fields_natural
            })
        
        return result
    
    def _clean_name(self, name: str) -> str:
        """Очищает имя для использования в качестве имени таблицы"""
        cleaned = str(name).strip().replace(' ', '_').replace('-', '_').lower()
        cleaned = ''.join(c if c.isalnum() or c == '_' else '_' for c in cleaned)
        # Убираем множественные подчеркивания
        while '__' in cleaned:
            cleaned = cleaned.replace('__', '_')
        return cleaned.strip('_')