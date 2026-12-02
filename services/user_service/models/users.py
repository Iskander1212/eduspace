"""User Service на MongoDB — пользователи и роли (UC-02).

В отличие от ЛР №2, где применялся SQLModel и таблица users, здесь документ
User хранится в коллекции users базы eduspace_users. Первичный ключ —
ObjectId MongoDB (PydanticObjectId), роли хранятся списком внутри документа.
"""
from datetime import datetime, timezone
from typing import List, Optional

from beanie import Document
from pydantic import BaseModel, Field


def utc_now() -> str:
    """Метка времени в формате ISO-8601 (UTC) — как в ЛР №2."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class User(Document):
    email: str
    password_hash: str
    display_name: str
    roles: List[str] = ["student"]          # student | teacher | admin
    status: str = "active"                  # active | blocked
    created_at: str = Field(default_factory=utc_now)

    class Settings:
        name = "users"


class UserSignUp(BaseModel):
    email: str
    password: str
    display_name: str
    role_code: str = "student"


class UserSignIn(BaseModel):
    email: str
    password: str


class UserUpdate(BaseModel):
    display_name: Optional[str] = None
    old_password: Optional[str] = None
    new_password: Optional[str] = None
    status: Optional[str] = None


class RoleAssign(BaseModel):
    role_code: str
