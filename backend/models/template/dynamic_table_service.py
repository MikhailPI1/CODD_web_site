import pandas as pd
from datetime import datetime
from sqlalchemy import Column, Date, DateTime, Float, Integer, String, Text, create_engine, inspect
from sqlalchemy.orm import Session
from typing import Type, Optional, Tuple

from backend.models.base import BaseDbModel
from backend.models.template.template_models import Template
from backend.models.stats_db.stats_db_models import StatsDBRegistry


class DynamicTableService:
    """Сервис для создания и управления динамическими таблицами данных"""
    
    def __init__(self, session: Session):
        self.session = session
        self.type_mapping = {
            'int64': Integer,
            'float64': Float,
            'object': String(255),
            'string': String(255),
            'datetime64[ns]': DateTime,
            'bool': Integer,
            'Integer': Integer,
            'Float': Float,  
            'String': String(255),
            'DateTime': DateTime,
            'Date': Date,
            'Text': Text,
        }
    
    def analyze_file_structure(self, file_path: str) -> Tuple[dict, list, list]:
        """Анализирует структуру файла и возвращает схему полей"""
        
        # Читаем файл
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path, nrows=100)  # Больше строк для лучшего анализа типов
        elif file_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_path, nrows=100)
        else:
            raise ValueError(f"Unsupported file format: {file_path}")
        
        # TODO: ДОБАВИТЬ ЛОГИКУ ПОЧИНКИ НЕИЗВЕСТНЫХ ТИПОВ ДАННЫХ (, -> . И ТАК ДАЛЕЕ)

        fields_db = {}  # Технические имена и типы для БД
        field_types = []  # Типы данных
        fields_natural = []  # Читаемые имена
        
        for column in df.columns:
            # Техническое имя для БД
            db_name = str(column).strip().replace(' ', '_').replace('-', '_').lower()
            db_name = ''.join(c if c.isalnum() or c == '_' else '_' for c in db_name)
            
            # Читаемое имя
            natural_name = str(column).strip()
            
            # Определяем тип данных
            col_data = df[column].dropna()
            
            if col_data.empty:
                field_type = 'String'
            else:
                dtype = str(col_data.dtype)
                if dtype in ['int64']:
                    field_type = 'Integer'
                elif dtype in ['float64']:
                    field_type = 'Float'
                elif 'datetime' in dtype:
                    field_type = 'DateTime'
                else:
                    # Проверяем, можно ли преобразовать в число
                    try:
                        pd.to_numeric(col_data.iloc[:min(50, len(col_data))])
                        field_type = 'Float'
                    except (ValueError, TypeError):
                        # Проверяем на даты
                        try:
                            pd.to_datetime(col_data.iloc[:min(10, len(col_data))])
                            field_type = 'DateTime'
                        except:
                            field_type = 'String'
            
            fields_db[db_name] = field_type
            field_types.append(field_type)
            fields_natural.append(natural_name)
        
        return fields_db, field_types, fields_natural
    
    def find_matching_template(self, fields_db: dict, field_types: list) -> Optional[Template]:
        """Ищет подходящий шаблон по структуре полей"""
        templates = Template.query(session=self.session).all()
        
        for template in templates:
            # Сравниваем структуру полей
            if (template.fields_db == fields_db and 
                template.field_types == field_types):
                return template
        
        return None
    
    def create_template(
        self, 
        template_name: str,
        fields_db: dict, 
        field_types: list, 
        fields_natural: list,
        description: str = None
    ) -> Template:
        """Создает новый шаблон"""
        
        template = Template.create(
            session=self.session,
            template_name=template_name,
            fields_db=fields_db,
            field_types=field_types, 
            fields_natural=fields_natural,
            description=description or f"Auto-generated template for {template_name}",
        )
        self.session.commit()
        return template
    
    def create_dynamic_table(self, table_name: str, template: Template) -> Type[BaseDbModel]:
        """Создает динамическую таблицу в БД на основе шаблона"""
        
        # Базовые атрибуты модели
        attributes = {
            '__tablename__': table_name,
            'id': Column(Integer, primary_key=True, autoincrement=True),
            '__table_args__': {'extend_existing': True},
        }
        
        # Добавляем поля согласно шаблону
        for field_name, field_type in template.fields_db.items():
            sql_type = self.type_mapping.get(field_type, String(255))
            attributes[field_name] = Column(sql_type, nullable=True)
        
        # Создаем динамический класс
        dynamic_class = type(f"{table_name.capitalize()}Data", (BaseDbModel,), attributes)
        
        # Создаем таблицу в БД
        dynamic_class.__table__.create(bind=self.session.get_bind(), checkfirst=True)
        
        return dynamic_class
    
    def get_model_class(self, table_name: str, template: Template) -> Type[BaseDbModel]:
        """Получает класс модели для существующей таблицы"""
        
        # Проверяем, существует ли таблица
        inspector = inspect(self.session.get_bind())
        if table_name not in inspector.get_table_names():
            # Создаем таблицу если её нет
            return self.create_dynamic_table(table_name, template)
        
        # Создаем класс для существующей таблицы
        attributes = {
            '__tablename__': table_name,
            'id': Column(Integer, primary_key=True, autoincrement=True),
            '__table_args__': {'extend_existing': True},
        }
        
        for field_name, field_type in template.fields_db.items():
            sql_type = self.type_mapping.get(field_type, String(255))
            attributes[field_name] = Column(sql_type, nullable=True)
        
        return type(f"{table_name.capitalize()}Data", (BaseDbModel,), attributes)
    
    def load_data_to_table(
        self, 
        file_path: str, 
        model_class: Type[BaseDbModel], 
        template: Template,
        check_duplicates: bool = True
    ) -> int:
        """Загружает данные из файла в таблицу"""
        
        # Читаем файл
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)
        
        # Приводим названия колонок к техническому формату
        df.columns = list(template.fields_db.keys())
        
        # Проверка дубликатов если нужно
        duplicates_count = 0
        if check_duplicates:
            existing_data = pd.read_sql_table(
                model_class.__tablename__, 
                self.session.get_bind()
            )
            if not existing_data.empty:
                # TODO: ПОТОМ СДЕЛАТЬ ПРОВЕРКУ ПОЛУЧШЕ
                merge_result = df.merge(existing_data, how='inner', indicator=True)
                duplicates_count = len(merge_result[merge_result['_merge'] == 'both'])
                
                # Убираем дубликаты
                df = df.merge(existing_data, how='left', indicator=True)
                df = df[df['_merge'] == 'left_only'].drop('_merge', axis=1)
        
        # Подготавливаем данные для вставки
        objects = []
        for _, row in df.iterrows():
            obj_data = {}
            
            for field_name in template.fields_db.keys():
                value = row[field_name]
                
                # Обрабатываем NaN значения
                if pd.isna(value):
                    obj_data[field_name] = None
                else:
                    obj_data[field_name] = value
            
            objects.append(model_class(**obj_data))
        
        # Массовая вставка
        inserted_count = 0
        if objects:
            self.session.bulk_save_objects(objects)
            self.session.commit()
            inserted_count = len(objects)
        
        return inserted_count
    
    def drop_table(self, table_name: str) -> bool:
        """Удаляет таблицу из БД"""
        try:
            self.session.execute(f'DROP TABLE IF EXISTS "{table_name}"')
            self.session.commit()
            return True
        except Exception as e:
            self.session.rollback()
            return False