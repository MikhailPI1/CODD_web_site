from sqlalchemy.orm import Session

from backend.models.template import Template
from backend.models.template.dynamic_table_service import DynamicTableService


def process_uploaded_file(file_path: str, session: Session, custom_name: str = ""):
    """Функция для обработки загруженного файла"""
    service = DynamicTableService(session)

    template, model_class = service.process_file(file_path, custom_name)
    return template, model_class
