import datetime
from sqlalchemy import inspect, Boolean, DateTime, ForeignKey, Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import BaseDbModel
from backend.models.template.template_models import Template
from backend.models.db import User


class StatsDBRegistry(BaseDbModel):
    """Реестр статистических баз данных - управляет созданием и доступом к динамическим таблицам"""
    
    __tablename__ = "stats_db_registry"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Имя таблицы в БД (техническое)
    db_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    
    # Ссылка на шаблон
    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id"), nullable=False)
    template: Mapped["Template"] = relationship("Template")
    
    # Метаданные
    display_name: Mapped[str] = mapped_column(String(200), nullable=True, comment="Читаемое название таблицы")
    description: Mapped[str] = mapped_column(Text, nullable=True)
    source_info: Mapped[dict] = mapped_column(JSON, nullable=True, comment="Информация об источнике данных")
    
    # Аудит
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    created_by: Mapped["User"] = relationship("User", foreign_keys=[created_by_id])
    
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, 
        default=datetime.datetime.utcnow, 
        onupdate=datetime.datetime.utcnow
    )
    updated_by_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=True)
    updated_by: Mapped["User"] = relationship("User", foreign_keys=[updated_by_id])
    
    # Настройки доступа
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, comment="Публичный доступ к данным")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, comment="Активность таблицы")
    
    # Статистика
    records_count: Mapped[int] = mapped_column(Integer, default=0, comment="Количество записей")
    last_data_update: Mapped[datetime.datetime] = mapped_column(DateTime, nullable=True)
    
    @property
    def table_exists(self, session) -> bool:
        """Проверяет существование таблицы в БД через переданную сессию"""
        engine = session.get_bind()  # Получаем engine из сессии
        inspector = inspect(engine)
        return self.db_name in inspector.get_table_names()

    def get_data_model_class(self):
        """Возвращает динамический класс модели для работы с данными"""
        from backend.models.template.dynamic_table_service import DynamicTableService
        
        service = DynamicTableService()
        return service.get_model_class(self.db_name, self.template)
    
    def update_records_count(self, session):
        """Обновляет счетчик записей"""
        if self.table_exists:
            model_class = self.get_data_model_class()
            self.records_count = session.query(model_class).count()
            self.last_data_update = datetime.datetime.utcnow()
            session.commit()