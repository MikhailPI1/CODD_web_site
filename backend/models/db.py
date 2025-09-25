from __future__ import annotations

import datetime
from enum import Enum
from typing import Any, Dict, List

from sqlalchemy import JSON, Boolean, Date, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import BaseDbModel

class Role(Enum):
    EDITOR = "editor"
    ADMIN = "admin"


class User(BaseDbModel):
    __tablename__ = 'user'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str] = mapped_column(String(100), nullable=True)
    middle_name: Mapped[str] = mapped_column(String(100), nullable=True)
    user_login: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    password_hashed: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    role: Mapped[Role] = mapped_column(SQLEnum(Role, native_enum=False), nullable=False)

    documents: Mapped[List[Document]] = relationship("Document", back_populates="uploaded_by")
    posts: Mapped[List[Posts]] = relationship("Posts", back_populates="uploaded_by")

class FileType(Enum):
    PDF = 'pdf'
    DOC = 'doc'
    DOCX = 'docx'


class AdminFileType(str, Enum):
    PDF = 'pdf'
    DOC = 'doc'
    DOCX = 'docx'
    CSV = 'csv'
    XLSX = 'xlsx'
    XLS = 'xls'


class Document(BaseDbModel):
    __tablename__ = 'documents'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey('user.id'), nullable=False)
    path: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True)

    uploaded_by: Mapped[User] = relationship("User", back_populates="documents")


class EditorDocument(BaseDbModel):
    __tablename__ = 'editor_documents'

    id: Mapped[int] = mapped_column(ForeignKey('documents.id'), primary_key=True)
    file_type: Mapped[FileType] = mapped_column(SQLEnum(FileType, native_enum=False), nullable=False)


class AdminDocument(BaseDbModel):
    __tablename__ = 'admin_documents'

    id: Mapped[int] = mapped_column(ForeignKey('documents.id'), primary_key=True)
    file_type: Mapped[AdminFileType] = mapped_column(SQLEnum(AdminFileType, native_enum=False), nullable=False)


class Sections(BaseDbModel):
    __tablename__ = 'sections'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    section_type: Mapped[str] = mapped_column(String(50), nullable=True)

    posts: Mapped[List[Posts]] = relationship("Posts", back_populates="section")


class Posts(BaseDbModel):
    __tablename__ = 'posts'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    section_id: Mapped[int] = mapped_column(ForeignKey('sections.id'), nullable=True)
    contents: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey('user.id'), nullable=False)

    uploaded_by: Mapped[User] = relationship("User", back_populates="posts")
    section: Mapped[Sections] = relationship("Sections", back_populates="posts")

class StatsDBRegistry(BaseDbModel):
    __tablename__ = "stats_db_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    db_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)

    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id"), nullable=False)

    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=False)
    created_by: Mapped["User"] = relationship("User", foreign_keys=[created_by_id])

    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    updated_by_id: Mapped[int] = mapped_column(ForeignKey("user.id"), nullable=True)
    updated_by: Mapped["User"] = relationship("User", foreign_keys=[updated_by_id])

    is_public: Mapped[bool] = mapped_column(Boolean, default=False)

