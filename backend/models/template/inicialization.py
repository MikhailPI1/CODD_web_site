from sqlalchemy.orm import Session

from backend.models.template import Template
from backend.models.template.template_service import TemplateService


def initialize_existing_templates(session: Session):
    """Инициализирует шаблоны для существующих таблиц"""

    # Шаблон для FinesData
    fines_template = Template(
        name="fines_data",
        fields={
            "date": "Date",
            "year": "Integer",
            "month": "Integer",
            "violations_count": "Integer",
            "decrees_count": "Integer",
            "fines_imposed": "Integer",
            "fines_collected": "Integer",
        },
        fields_order=["date", "year", "month", "violations_count", "decrees_count", "fines_imposed", "fines_collected"],
    )

    # Шаблон для EvacuationRoute
    evacuation_route_template = Template(
        name="evacuation_routes",
        fields={"year": "Integer",
                "month": "Integer",
                "route_path": "Text"},
        fields_order=["year", "month", "route_path"],
    )

    # Шаблон для Evacuations
    evacuations_template = Template(
        name="evacuations",
        fields={
            "date": "Date",
            "year": "Integer",
            "month": "Integer",
            "route_id": "Integer",
            "evacuators_count": "Integer",
            "call_count": "Integer",
            "evacuations_count": "Integer",
            "collected_sum": "Integer",
        },
        fields_order=[
            "date",
            "year",
            "month",
            "route_id",
            "evacuators_count",
            "call_count",
            "evacuations_count",
            "collected_sum",
        ],
    )

    traffic_light_template = Template(
        name="traffic_lights",
        fields={
            "address": "String",
            "light_type": "String",
            "installation_year": "Integer",
            "worked": "Integer"
        },
        fields_order=["address", "light_type", "installation_year", "worked"],
    )

    existing_templates = session.query(Template).all()
    existing_names = [t.name for t in existing_templates]

    for template in [fines_template, evacuation_route_template, evacuations_template, traffic_light_template]:
        if template.name not in existing_names:
            session.add(template)

    session.commit()


def process_uploaded_file(file_path: str, session: Session, custom_name: str = None):
    """Функция для обработки загруженного файла"""
    service = TemplateService(session)

    # Инициализируем существующие шаблоны (при первом запуске)
    initialize_existing_templates(session)

    template, model_class = service.process_file(file_path, custom_name)
    return template, model_class
