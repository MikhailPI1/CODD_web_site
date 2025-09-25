from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, validator

from backend.models.db import AdminFileType, FileType, Role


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


class DocumentBase(BaseModel):
    original_filename: str
    description: Optional[str] = None


class DocumentCreate(DocumentBase):
    pass


class DocumentResponse(BaseModel):
    id: int
    original_filename: str
    filename: str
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


class SectionBase(BaseModel):
    name: str
    section_type: Optional[str]


class SectionResponse(SectionBase):
    id: int


class PostBase(BaseModel):
    name: str
    section_id: Optional[int] = None
    contents: Dict[str, Any]


class PostCreate(PostBase):
    uploaded_by_id: int


class PostResponse(PostBase):
    id: int
    uploaded_by_id: int
    uploaded_at: Optional[datetime]

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str


class TokenData(BaseModel):
    user_id: Optional[int]


class FileResponse(BaseModel):
    path: str
    filename: str
    media_type: str
