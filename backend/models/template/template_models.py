from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import BaseDbModel


class Template(BaseDbModel):
    """Модель для хранения шаблонов таблиц"""

    __tablename__ = "templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    # Структура полей: {"field_name": "field_type", ...}
    fields: Mapped[dict] = mapped_column(JSON, nullable=False)
    # Типы полей в правильном порядке: ["Integer", "String", ...]
    fields_order: Mapped[list] = mapped_column(JSON, nullable=False)
