from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

class User(SQLModel, table=True):
    __tablename__ = "users"
    user_id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True, max_length=255)
    password_hash: str = Field(max_length=255)
    display_name: str = Field(max_length=120)
    status: str = Field(default="active", max_length=32)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: str = Field(default_factory=utc_now_iso)

class UserRole(SQLModel, table=True):
    __tablename__ = "user_roles"
    user_id: int = Field(foreign_key="users.user_id", primary_key=True)
    role_code: str = Field(primary_key=True, max_length=32)
    assigned_at: str = Field(default_factory=utc_now_iso)

class UserCreate(SQLModel):
    email: str
    password: str
    display_name: str
    role_code: str = "student"

class UserSignIn(SQLModel):
    email: str
    password: str

class UserUpdate(SQLModel):
    display_name: Optional[str] = None
    email: Optional[str] = None
    status: Optional[str] = None
    old_password: Optional[str] = None
    new_password: Optional[str] = None
