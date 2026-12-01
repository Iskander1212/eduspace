from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import UniqueConstraint
from sqlmodel import SQLModel, Field

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

class Course(SQLModel, table=True):
    __tablename__ = "courses"
    course_id: Optional[int] = Field(default=None, primary_key=True)
    owner_user_id: int = Field(index=True)
    title: str = Field(max_length=200)
    description: str
    price_minor: int = Field(default=0, ge=0)
    currency: str = Field(default="RUB", max_length=3)
    status: str = Field(default="pending_moderation", max_length=32)
    created_at: str = Field(default_factory=utc_now_iso)

class CourseModule(SQLModel, table=True):
    __tablename__ = "course_modules"
    module_id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(foreign_key="courses.course_id", index=True)
    title: str = Field(max_length=200)
    position: int = Field(default=1)

class Lesson(SQLModel, table=True):
    __tablename__ = "lessons"
    lesson_id: Optional[int] = Field(default=None, primary_key=True)
    module_id: int = Field(foreign_key="course_modules.module_id", index=True)
    title: str = Field(max_length=200)
    content_url: str = Field(default="", max_length=500)
    position: int = Field(default=1)

class Enrollment(SQLModel, table=True):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("course_id", "user_id", name="uq_course_user"),)
    enrollment_id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(foreign_key="courses.course_id", index=True)
    user_id: int = Field(index=True)
    status: str = Field(default="active", max_length=32)
    enrolled_at: str = Field(default_factory=utc_now_iso)

class CourseUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price_minor: Optional[int] = None
    status: Optional[str] = None

class EnrollRequest(SQLModel):
    user_id: int
