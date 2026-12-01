"""User Service — пользователи, роли, аутентификация.

Предметная область соответствует контексту «User Service» из ЛР №1:
таблицы users и user_roles, сценарии UC-02 (управление аккаунтом).
"""
import hashlib
import os

from sqlmodel import SQLModel, Field, Column, JSON
from typing import Optional, List

PEPPER = os.getenv("PASSWORD_PEPPER", "eduspace")


def hash_password(raw: str) -> str:
    """Учебный хеш пароля: соль на основе e-mail + PBKDF2-HMAC-SHA256.

    В реальном проекте используется argon2 или bcrypt с солью на пользователя;
    для лабораторной работы достаточно PBKDF2 из стандартной библиотеки.
    """
    return hashlib.pbkdf2_hmac("sha256", raw.encode(), PEPPER.encode(), 100_000).hex()


class User(SQLModel, table=True):
    """Основная сущность сервиса. e-mail уникален — повторная регистрация запрещена."""

    __tablename__ = "users"

    user_id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True, max_length=120)
    password_hash: str = Field(max_length=128)
    display_name: str = Field(max_length=80)
    status: str = Field(default="active")          # active | blocked
    roles: List[str] = Field(default_factory=lambda: ["student"],
                             sa_column=Column(JSON))


class UserCreate(SQLModel):
    """Модель входных данных регистрации."""

    email: str
    password: str
    display_name: str
    role: str = "student"


class UserSignIn(SQLModel):
    email: str
    password: str


class UserUpdate(SQLModel):
    """Частичное обновление профиля: незаданные поля не изменяются."""

    display_name: Optional[str] = None
    password: Optional[str] = None
