import datetime
import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi_sqlalchemy import db

from backend.exceptions import ErrorTypeFormat, LowToleranceLevel, ObjectNotFound, UserNotHaveDocument
from backend.models.db import AdminDocument, AdminFileType, Document, EditorDocument, FileType
from backend.schemas.base import StatusResponseModel
from backend.schemas.models import DocumentResponse, FileResponse, ListDocumentResponse, UserResponse
from backend.settings import get_settings
from backend.utils.auth import get_current_user


settings = get_settings()

document = APIRouter(prefix="/documents", tags=["documents"])


def get_file_type(filename: str) -> FileType:
    """Определяем тип файла по расширению"""
    ext = filename.lower().split('.')[-1]
    try:
        return FileType(ext)
    except ValueError:
        raise ErrorTypeFormat(ext)


def validate_file_type(filename: str, user_role: str) -> bool:
    """Проверяет разрешен ли тип файла для роли пользователя"""
    file_extension = filename.split('.')[-1].lower() if '.' in filename else ''

    if user_role == "admin":
        return file_extension in settings.ALLOWED_ADMIN_FILE_TYPES
    elif user_role == "editor":
        return file_extension in settings.ALLOWED_EDITOR_FILE_TYPES
    else:
        return False


def get_allowed_file_types(user_role: str) -> list:
    """Возвращает список разрешенных типов файлов для роли"""
    if user_role == "admin":
        return list(settings.ALLOWED_ADMIN_FILE_TYPES)
    elif user_role == "editor":
        return list(settings.ALLOWED_EDITOR_FILE_TYPES)
    return []


@document.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    description: Optional[str] = Form(None),
    current_user: UserResponse = Depends(get_current_user),
) -> DocumentResponse:

    if not file.filename or not validate_file_type(file.filename, current_user.role.value):
        allowed_types = get_allowed_file_types(current_user.role.value)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Недопустимый тип файла. Разрешены: {', '.join(allowed_types)}",
        )

    contents = await file.read()
    if len(contents) > settings.MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Файл слишком большой. Максимальный размер: {settings.MAX_FILE_SIZE // 1024 // 1024}MB",
        )

    file_extension = f".{file.filename.split('.')[-1]}"
    unique_filename = f"{uuid.uuid4()}{file_extension}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    with open(file_path, "wb") as f:
        f.write(contents)

    try:
        file_type = get_file_type(file.filename)

        document = Document.create(
            session=db.session,
            filename=unique_filename,
            original_filename=file.filename,
            file_size=len(contents),
            uploaded_by_id=current_user.id,
            path=file_path,
            description=description,
            uploaded_at=datetime.datetime.now(),
        )

        db.session.add(document)
        db.session.commit()
        db.session.refresh(document)

        if current_user.role.value == "admin":
            admin_doc = AdminDocument.create(
                session=db.session, id=document.id, file_type=AdminFileType(file.filename.split('.')[-1].lower())
            )
            db.session.add(admin_doc)
        else:
            editor_doc = EditorDocument.create(
                session=db.session, id=document.id, file_type=FileType(file.filename.split('.')[-1].lower())
            )
            db.session.add(editor_doc)

        db.session.commit()
        db.session.refresh(document)
        return DocumentResponse.model_validate(document.__dict__)

    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        db.session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Ошибка при сохранении документа: {str(e)}"
        )


@document.get("/", response_model=ListDocumentResponse)
async def get_my_documents(current_user: UserResponse = Depends(get_current_user)):
    """Получить все документы пользователя"""
    documents = (
        db.session.query(Document)
        .filter(Document.uploaded_by_id == current_user.id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )

    documents_list = [DocumentResponse.model_validate(doc) for doc in documents]
    return ListDocumentResponse(documents=documents_list)


@document.get("/{document_id}", response_model=DocumentResponse)
async def get_document_id(document_id: int, current_user: UserResponse = Depends(get_current_user)) -> DocumentResponse:
    """Получить конкретный документ"""
    document = (
        db.session.query(Document)
        .filter(Document.id == document_id, Document.uploaded_by_id == current_user.id)
        .first()
    )

    if not document:
        raise ObjectNotFound(Document, document_id)

    return DocumentResponse.model_validate(document)


@document.get("/all/{user_id}", response_model=ListDocumentResponse)
async def get_documents_user_id(
    user_id: int, current_user: UserResponse = Depends(get_current_user)
) -> ListDocumentResponse:
    """Получить конкретный документ"""
    documents = db.session.query(Document).filter(Document.uploaded_by_id == user_id).all()

    if not document:
        raise UserNotHaveDocument(user_id)

    documents_list = [DocumentResponse.model_validate(doc) for doc in documents]
    return ListDocumentResponse(documents=documents_list)


@document.delete("/{document_id}")
async def delete_document(document_id: int, current_user: UserResponse = Depends(get_current_user)):
    """Удалить документ"""
    document = (
        db.session.query(Document)
        .filter(Document.id == document_id, Document.uploaded_by_id == current_user.id)
        .first()
    )

    if not document:
        raise ObjectNotFound(Document, document_id)

    try:
        if os.path.exists(document.path):
            os.remove(document.path)

        admin_doc = db.session.query(AdminDocument).filter(AdminDocument.id == document_id).first()
        editor_doc = db.session.query(EditorDocument).filter(EditorDocument.id == document_id).first()

        if admin_doc:
            db.session.delete(admin_doc)
        if editor_doc:
            db.session.delete(editor_doc)

        db.session.delete(document)
        db.session.commit()

        return StatusResponseModel(status="Success", message="Document has been deleted", ru="Документ удален.")

    except Exception as e:
        db.session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Ошибка при удалении документа: {str(e)}"
        )


@document.get("/admin/all", response_model=ListDocumentResponse)
async def get_all_documents(current_user: UserResponse = Depends(get_current_user)) -> ListDocumentResponse:
    """Получить все документы (только для админов)"""
    if current_user.role.value != "admin":
        raise LowToleranceLevel()

    documents = db.session.query(Document).order_by(Document.uploaded_at.desc()).all()

    return ListDocumentResponse.model_validate(documents)


@document.get("/download/{document_id}")
async def download_document(document_id: int, current_user: UserResponse = Depends(get_current_user)):
    """Скачать документ - ручка для админ-панели"""
    document = (
        db.session.query(Document)
        .filter(Document.id == document_id, Document.uploaded_by_id == current_user.id)
        .first()
    )

    if not document and current_user.role.value == "admin":
        document = db.session.query(Document).filter(Document.id == document_id).first()

    if not document:
        raise ObjectNotFound(Document, document_id)

    if not os.path.exists(document.path):
        raise HTTPException(status_code=404, detail="Файл не найден")

    return FileResponse(path=document.path, filename=document.original_filename, media_type='application/octet-stream')
