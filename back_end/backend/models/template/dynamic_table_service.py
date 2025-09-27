from typing import Optional, Tuple, Type
import re
from datetime import datetime

import pandas as pd
from sqlalchemy import Column, Date, DateTime, Float, Integer, MetaData, String, Table, Text, inspect
from sqlalchemy.orm import Session

from backend.models.base import BaseDbModel
from backend.models.template.template_models import Template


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

    def clean_column_name(self, name: str) -> str:
        """Очищает имя колонки для использования в БД"""
        # Убираем лишние пробелы
        cleaned = str(name).strip()
        
        # Заменяем пробелы и спецсимволы на подчеркивания
        cleaned = re.sub(r'[^\w\u0400-\u04FF]', '_', cleaned)
        
        # Убираем множественные подчеркивания
        while '__' in cleaned:
            cleaned = cleaned.replace('__', '_')
        
        # Убираем подчеркивания в начале и конце
        cleaned = cleaned.strip('_')
        
        # Если начинается с цифры, добавляем префикс
        if cleaned and cleaned[0].isdigit():
            cleaned = f'col_{cleaned}'
        
        # Если пустое имя, генерируем дефолтное
        if not cleaned:
            cleaned = 'unnamed_column'
            
        return cleaned.lower()

    def detect_date_format(self, series) -> str:
        """Определяет формат даты в серии"""
        sample = series.dropna().head(10)
        
        for value in sample:
            str_val = str(value).strip()
            
            # MM/DD/YYYY или M/D/YYYY
            if re.match(r'^\d{1,2}/\d{1,2}/\d{4}$', str_val):
                return 'american'
            # DD.MM.YYYY или D.M.YYYY  
            elif re.match(r'^\d{1,2}\.\d{1,2}\.\d{4}$', str_val):
                return 'european'
            # YYYY-MM-DD
            elif re.match(r'^\d{4}-\d{1,2}-\d{1,2}$', str_val):
                return 'iso'
            # DD/MM/YYYY (нужно различать с american)
            elif re.match(r'^\d{1,2}/\d{1,2}/\d{4}$', str_val):
                # Пробуем определить по значению дня/месяца
                parts = str_val.split('/')
                if len(parts) == 3:
                    first_num, second_num = int(parts[0]), int(parts[1])
                    if first_num > 12:  # Первое число явно день
                        return 'european_slash'
                    elif second_num > 12:  # Второе число явно день
                        return 'american'
        
        return 'american'  # По умолчанию американский

    def convert_date_string(self, date_str, date_format: str) -> str:
        """Конвертирует дату в стандартный формат YYYY-MM-DD"""
        if pd.isna(date_str) or date_str == '':
            return None
            
        try:
            str_val = str(date_str).strip()
            
            if date_format == 'american':
                # MM/DD/YYYY -> YYYY-MM-DD
                dt = datetime.strptime(str_val, '%m/%d/%Y')
            elif date_format == 'european':
                # DD.MM.YYYY -> YYYY-MM-DD  
                dt = datetime.strptime(str_val, '%d.%m.%Y')
            elif date_format == 'european_slash':
                # DD/MM/YYYY -> YYYY-MM-DD
                dt = datetime.strptime(str_val, '%d/%m/%Y')
            elif date_format == 'iso':
                # YYYY-MM-DD уже в нужном формате
                dt = datetime.strptime(str_val, '%Y-%m-%d')
            else:
                # Пытаемся pandas
                dt = pd.to_datetime(str_val)
                
            return dt.strftime('%Y-%m-%d')
            
        except (ValueError, TypeError):
            return None

    def analyze_file_structure(self, file_path: str) -> Tuple[dict, list, list]:
        """Анализирует структуру файла и возвращает схему полей"""

        # Читаем файл
        if file_path.endswith('.csv'):
            # Пробуем разные разделители и кодировки
            try:
                df = pd.read_csv(file_path, nrows=100, encoding='utf-8')
            except UnicodeDecodeError:
                try:
                    df = pd.read_csv(file_path, nrows=100, encoding='cp1251')
                except:
                    df = pd.read_csv(file_path, nrows=100, encoding='latin-1')
        elif file_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_path, nrows=100)
        else:
            raise ValueError(f"Unsupported file format: {file_path}")

        fields_db = {}  # Технические имена и типы для БД
        field_types = []  # Типы данных
        fields_natural = []  # Читаемые имена

        for column in df.columns:
            # Техническое имя для БД
            db_name = self.clean_column_name(column)
            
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
                        sample_values = col_data.iloc[:min(10, len(col_data))].astype(str)
                        date_like_count = 0
                        
                        for val in sample_values:
                            if re.match(r'^\d{1,2}[/.]\d{1,2}[/.]\d{4}$', val) or re.match(r'^\d{4}-\d{1,2}-\d{1,2}$', val):
                                date_like_count += 1
                        
                        if date_like_count >= len(sample_values) * 0.7:  # 70% значений похожи на даты
                            field_type = 'Date'
                        else:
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
            if template.fields_db == fields_db and template.field_types == field_types:
                return template

        return None

    def create_template(
        self, template_name: str, fields_db: dict, field_types: list, fields_natural: list, description: str = None
    ) -> Template:
        """Создает новый шаблон"""

        template = Template.create(
            session=self.session,
            template_name=template_name,
            fields_db=fields_db,
            field_types=field_types,
            fields_natural=fields_natural,
            description=description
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

        inspector = inspect(self.session.get_bind())
        if table_name not in inspector.get_table_names():
            return self.create_dynamic_table(table_name, template)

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
        self, file_path: str, model_class: Type[BaseDbModel], template: Template, check_duplicates: bool = True
    ) -> int:
        """Загружает данные из файла в таблицу с обработкой дат"""

        # Читаем файл полностью
        if file_path.endswith('.csv'):
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
            except UnicodeDecodeError:
                try:
                    df = pd.read_csv(file_path, encoding='cp1251')
                except:
                    df = pd.read_csv(file_path, encoding='latin-1')
        else:
            df = pd.read_excel(file_path)

        # Приводим названия колонок к техническому формату
        original_columns = list(df.columns)
        df.columns = list(template.fields_db.keys())

        # Обрабатываем данные по типам
        for field_name, field_type in template.fields_db.items():
            if field_name in df.columns:
                column_data = df[field_name]
                
                if field_type in ['Date', 'DateTime']:
                    # Определяем формат дат
                    date_format = self.detect_date_format(column_data)
                    print(f"Detected date format for {field_name}: {date_format}")
                    
                    # Конвертируем даты
                    df[field_name] = column_data.apply(lambda x: self.convert_date_string(x, date_format))
                    
                elif field_type == 'Integer':
                    # Обрабатываем целые числа
                    df[field_name] = pd.to_numeric(column_data, errors='coerce').fillna(0).astype(int)
                    
                elif field_type == 'Float':
                    # Обрабатываем дробные числа (заменяем запятые на точки)
                    df[field_name] = column_data.astype(str).str.replace(',', '.', regex=False)
                    df[field_name] = pd.to_numeric(df[field_name], errors='coerce').fillna(0.0)

        # Проверка дубликатов если нужно
        duplicates_count = 0
        if check_duplicates:
            try:
                existing_data = pd.read_sql_table(model_class.__tablename__, self.session.get_bind())
                if not existing_data.empty:
                    # Простая проверка дубликатов по всем полям
                    merge_result = df.merge(existing_data.drop('id', axis=1, errors='ignore'), 
                                         how='inner', indicator=True)
                    duplicates_count = len(merge_result[merge_result['_merge'] == 'both'])

                    # Убираем дубликаты
                    df = df.merge(existing_data.drop('id', axis=1, errors='ignore'), 
                                 how='left', indicator=True)
                    df = df[df['_merge'] == 'left_only'].drop('_merge', axis=1)
                    
            except Exception as e:
                print(f"Warning: Could not check for duplicates: {e}")

        # Подготавливаем данные для вставки
        objects = []
        for _, row in df.iterrows():
            obj_data = {}

            for field_name in template.fields_db.keys():
                if field_name in row:
                    value = row[field_name]

                    # Обрабатываем None/NaN значения
                    if pd.isna(value) or value == '' or value == 'None':
                        obj_data[field_name] = None
                    else:
                        obj_data[field_name] = value

            objects.append(model_class(**obj_data))

        # Массовая вставка батчами для больших файлов
        inserted_count = 0
        if objects:
            batch_size = 1000
            for i in range(0, len(objects), batch_size):
                batch = objects[i:i + batch_size]
                self.session.bulk_save_objects(batch)
                self.session.commit()
                inserted_count += len(batch)
                print(f"Inserted batch {i//batch_size + 1}: {len(batch)} records")

        print(f"Total inserted: {inserted_count} records")
        return inserted_count

    def drop_table(self, table_name: str) -> bool:
        """Удаляет таблицу из БД"""
        try:
            inspector = inspect(self.session.get_bind())
            if table_name not in inspector.get_table_names():
                return True

            metadata = MetaData()
            table = Table(table_name, metadata, autoload_with=self.session.get_bind())
            table.drop(self.session.get_bind())
            self.session.commit()
            return True
        except Exception as e:
            print(f"Error dropping table {table_name}: {e}")
            self.session.rollback()
            return False