import os
import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session

from backend.models.template import Template, BaseDbModel
from backend.models.db import StatsDBRegistry
from backend.models.db import User
from backend.models.template import TemplateService


class StatsDBService:
    def __init__(self, session: Session):
        self.session = session
        self.template_service = TemplateService(session)

    def validate_dataframe(self, df: pd.DataFrame, template: Template) -> bool:
        clean_cols = [str(c).strip().replace(" ", "_").lower() for c in df.columns]
        return clean_cols == template.fields_order

    def process_file(
        self,
        file_path: str,
        created_by: int,
        custom_table_name: str | None = None,
        is_public: bool = True,
    ) -> tuple[Template, StatsDBRegistry, type[BaseDbModel]]:
        """
        Основной метод:
        1. Анализирует структуру файла
        2. Подбирает или создаёт шаблон
        3. Валидирует DataFrame
        4. Загружает данные в таблицу
        5. Создаёт запись в StatsDBRegistry
        """
        # 1. Анализируем структуру
        fields, fields_order = self.template_service.analyze_file_structure(file_path)

        # 2. Пытаемся найти шаблон
        template = self.template_service.find_matching_template(fields, fields_order)
        if template:
            table_name = template.name
            model_class = self.template_service.create_dynamic_table(table_name, fields, fields_order)
        else:
            # Генерируем имя
            if custom_table_name:
                table_name = custom_table_name
            else:
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                table_name = f"{base_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                table_name = table_name.lower().replace(" ", "_")

            template = self.template_service.create_new_template(table_name, fields, fields_order)
            model_class = self.template_service.create_dynamic_table(table_name, fields, fields_order)

        # 3. Загружаем данные в DataFrame
        if file_path.endswith(".csv"):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)

        # 4. Валидация
        if not self.validate_dataframe(df, template):
            raise ValueError("Файл не соответствует шаблону")

        # 5. Записываем данные в таблицу
        self.template_service.load_data_to_table(file_path, model_class, fields_order)

        # 6. Создаём запись в StatsDBRegistry
        registry = StatsDBRegistry.create(
            session=self.session,
            db_name=template.name,
            template_id=template.id,
            created_by=created_by,
            is_public=is_public,
        )
        self.session.commit()

        return template, registry, model_class

