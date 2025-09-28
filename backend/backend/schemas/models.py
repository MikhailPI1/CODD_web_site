from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, validator

from backend.models.db import AdminFileType, FileType, Role


class PostStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"


class UserBase(BaseModel):
    user_login: str
    first_name: str
    last_name: str
    middle_name: Optional[str]
    role: Role


class UserCreate(BaseModel):
    user_login: str
    password: str
    role: Role

    @validator('password')
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v

    @validator('role', pre=True)
    def validate_role(cls, v):
        if isinstance(v, str):
            v_lower = v.lower()
            if v_lower == 'editor':
                return Role.EDITOR
            elif v_lower == 'admin':
                return Role.ADMIN
        return v


class UserLogin(BaseModel):
    user_login: str
    password: str


class UserResponse(BaseModel):
    id: int
    user_login: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    middle_name: Optional[str] = None
    role: Role
    is_active: bool
    class Config:
        orm_mode = True


class DocumentBase(BaseModel):
    original_filename: str
    description: Optional[str] = None


class DocumentCreate(DocumentBase):
    pass


class DocumentResponse(BaseModel):
    id: int
    original_filename: str
    file_size: int
    uploaded_at: datetime
    uploaded_by_id: int
    path: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class ListDocumentResponse(BaseModel):
    documents: List[DocumentResponse]


class EditorDocumentResponse(DocumentResponse):
    file_type: FileType


class AdminDocumentResponse(DocumentResponse):
    file_type: AdminFileType


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str
    role: Role


class TokenData(BaseModel):
    user_id: Optional[int]


class FileResponse(BaseModel):
    path: str
    filename: str
    media_type: str


class PostCreate(BaseModel):
    name: str
    section_id: Optional[int] = None
    contents: Dict[str, Any]
    status: PostStatus = PostStatus.DRAFT
    created_at: datetime


class PostUpdate(BaseModel):
    name: Optional[str] = None
    section_id: Optional[int] = None
    contents: Optional[Dict[str, Any]] = None
    status: Optional[PostStatus] = None
    created_at: datetime


class PostResponse(BaseModel):
    id: int
    name: str
    section_id: Optional[int] = None
    uploaded_by_id: int
    contents: Optional[Dict[str, Any]] = None
    created_at: datetime


class ListPostResponse(BaseModel):
    posts: List[PostResponse]


class SectionResponse(BaseModel):
    id: int
    name: str
    section_type: Optional[str] = None
    created_at: datetime


class ListSectionResponse(BaseModel):
    sections: List[SectionResponse]
