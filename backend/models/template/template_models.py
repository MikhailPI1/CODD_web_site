from sqlalchemy import JSON, String, Text, Integer, Boolean
from sqlalchemy.orm import Mapped, mapped_column

from backend.models.base import BaseDbModel


class Template(BaseDbModel):
    """Модель для хранения ТОЛЬКО схем таблиц, без данных"""
    
    @classmethod
    @property
    def __tablename__(cls) -> str:
        return "templates"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    
    # Схема полей с типами данных: {"field_name": "field_type", ...}
    fields_db: Mapped[dict] = mapped_column(JSON, nullable=False, comment="Схема полей для БД")
    
    # Типы полей для валидации: ["Integer", "String", "Float", ...]  
    field_types: Mapped[list] = mapped_column(JSON, nullable=False, comment="Типы полей в порядке колонок")
    
    # Естественные имена полей для отображения: ["Количество нарушений", "Сумма штрафов", ...]
    fields_natural: Mapped[list] = mapped_column(JSON, nullable=False, comment="Читаемые имена полей")
    
    
    @property
    def fields_db_names(self) -> list[str]:
        """Возвращает список технических имен полей для БД"""
        return list(self.fields_db.keys())
    
    def validate_data_structure(self, df_columns: list) -> bool:
        """Проверяет соответствие структуры DataFrame шаблону"""
        # Приводим колонки к стандартному виду
        clean_columns = [str(col).strip().replace(" ", "_").lower() for col in df_columns]
        template_fields = [field.lower() for field in self.fields_db_names]
        
        return clean_columns == template_fields
    
    def get_display_mapping(self) -> dict:
        """Возвращает маппинг технических имен на читаемые"""
        return dict(zip(self.fields_db_names, self.fields_natural))