from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Query
from fastapi_sqlalchemy import db
from sqlalchemy import inspect, text, table, literal_column

from sqlalchemy.orm import Session
from utils.load_intoDF import load, load_from_db


analytics = APIRouter(prefix="/analytics", tags=["analytics"])


@analytics.get("/table")
def get_table_from_db(session):
    """
    Загружает таблицу и отдает данные в JSON
    """
    existing_user = db.session.query(User).filter(User.user_login == user_data.user_login).first()

    df, fields, fields_order = load_from_db()
    return {
        "fields": fields,
        "fields_order": fields_order,
        "data": df.to_dict(orient="records"),
    }


@analytics.get("/table")
def get_table_from_file(file_path: str, session):
    """
    Загружает таблицу и отдает данные в JSON
    """
    df, fields, fields_order = load(file_path)
    return {
        "fields": fields,
        "fields_order": fields_order,
        "data": df.to_dict(orient="records"),
    }
