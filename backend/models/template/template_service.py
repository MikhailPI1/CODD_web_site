import pandas as pd
from sqlalchemy import Column, Date, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Session

from backend.models.template import BaseDbModel, Template


class TemplateService:
    def __init__(self, session: Session):
        self.session = session
        self.type_mapping = {
            'int64': Integer,
            'float64': Float,
            'object': String(255),
            'string': String(255),
            'datetime64[ns]': DateTime,
            'bool': Integer,  # SQLite doesn't support Boolean well
        }

    def pandas_type_to_sql(self, pandas_type: str) -> type:
        """Конвертирует тип pandas в тип SQLAlchemy"""
        return self.type_mapping.get(str(pandas_type), String(255))

    def analyze_file_structure(self, file_path: str) -> tuple[dict, list]:
        """Анализирует структуру файла и возвращает схему полей и их порядок"""
        # Читаем файл
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path, nrows=10)  # Читаем первые 10 строк для анализа
        elif file_path.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(file_path, nrows=10)
        else:
            raise ValueError(f"Unsupported file format: {file_path}")

        # Анализируем типы данных
        fields = {}
        fields_order = []

        for i, column in enumerate(df.columns):
            # Очищаем название колонки от лишних символов
            clean_column = str(column).strip().replace(' ', '_').lower()
            fields_order.append(clean_column)

            # Определяем тип данных колонки
            col_data = df[column].dropna()

            if col_data.empty:
                fields[clean_column] = 'String'
            else:
                dtype = str(col_data.dtype)
                if dtype in ['int64', 'float64']:
                    fields[clean_column] = 'Numeric'
                elif 'datetime' in dtype:
                    fields[clean_column] = 'DateTime'
                else:
                    # Проверяем, можно ли преобразовать в число
                    try:
                        pd.to_numeric(col_data)
                        fields[clean_column] = 'Numeric'
                    except (ValueError, TypeError):
                        fields[clean_column] = 'String'

        return fields, fields_order

    def find_matching_template(self, fields: dict, fields_order: list) -> Template | None:
        """Ищет подходящий шаблон по структуре полей"""
        templates = Template.query(session=self.session).all()

        for template in templates:
            template_fields = template.fields
            template_order = template.fields_order

            # Сравниваем поля и их порядок
            if set(fields.keys()) == set(template_fields.keys()) and fields_order == template_order:
                return template

        return None

    def create_new_template(self, table_name: str, fields: dict, fields_order: list) -> Template:
        """Создает новый шаблон в базе данных"""
        template = Template.create(
            session=self.session,
            name=table_name,
            fields=fields,
            fields_order=fields_order,
            description=f"Auto-generated template for {table_name}",
        )
        return template

    def create_dynamic_table(self, table_name: str, fields: dict, fields_order: list):
        """Создает динамическую таблицу в базе данных"""
        # Базовые атрибуты модели
        attributes = {
            '__tablename__': table_name,
            'id': Column(Integer, primary_key=True, autoincrement=True),
            '__table_args__': {'extend_existing': True},
        }

        # Добавляем поля согласно порядку
        sql_type_mapping = {
            'String': String(255),
            'Numeric': Float,
            'Integer': Integer,
            'DateTime': DateTime,
            'Date': Date,
            'Text': Text,
        }

        for field_name in fields_order:
            field_type = fields[field_name]
            sql_type = sql_type_mapping.get(field_type, String(255))
            attributes[field_name] = Column(sql_type, nullable=True)

        # Создаем динамический класс
        dynamic_class = type(f"{table_name.capitalize()}", (BaseDbModel,), attributes)

        # Создаем таблицу в БД
        dynamic_class.__table__.create(bind=self.session.get_bind(), checkfirst=True)

        return dynamic_class

    def load_data_to_table(self, file_path: str, model_class, fields_order: list):
        """Загружает данные из файла в таблицу"""
        # Читаем весь файл
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)

        # Подготавливаем данные
        objects = []
        for _, row in df.iterrows():
            obj_data = {'id': None}  # ID будет autoincrement

            for i, original_col in enumerate(df.columns):
                clean_col = fields_order[i]
                value = row[original_col]

                # Обрабатываем NaN значения
                if pd.isna(value):
                    obj_data[clean_col] = None
                else:
                    obj_data[clean_col] = value

            objects.append(model_class(**obj_data))

        # Массовая вставка
        if objects:
            self.session.bulk_save_objects(objects)
            self.session.commit()

    def process_file(self, file_path: str, custom_table_name: str = None):
        """Основной метод обработки файла"""
        # Анализируем структуру файла
        fields, fields_order = self.analyze_file_structure(file_path)

        # Ищем подходящий шаблон
        template = self.find_matching_template(fields, fields_order)

        if template:
            # Используем существующий шаблон
            table_name = template.name
            print(f"Found matching template: {table_name}")

            # Получаем класс модели (упрощенно - в реальности нужно кэшировать)
            model_class = self.create_dynamic_table(table_name, fields, fields_order)

        else:
            # Создаем новый шаблон и таблицу
            if custom_table_name:
                table_name = custom_table_name
            else:
                # Генерируем имя на основе имени файла и даты
                import os
                from datetime import datetime

                base_name = os.path.splitext(os.path.basename(file_path))[0]
                table_name = f"{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                table_name = table_name.lower().replace(' ', '_')

            # Создаем шаблон
            template = self.create_new_template(table_name, fields, fields_order)

            # Создаем таблицу
            model_class = self.create_dynamic_table(table_name, fields, fields_order)

            print(f"Created new template and table: {table_name}")

        # Загружаем данные
        self.load_data_to_table(file_path, model_class, fields_order)
        print(f"Data loaded successfully into {table_name}")

        return template, model_class
