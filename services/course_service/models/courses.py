"""Course Service — каталог, модули, уроки, записи на курс.

Соответствует контексту «Course Service» из ЛР №1:
courses, course_modules, lessons, enrollments. Сценарии UC-01, UC-03, UC-07, UC-10.
"""
from typing import Optional, List
from sqlmodel import SQLModel, Field


class Course(SQLModel, table=True):
    __tablename__ = "courses"

    course_id: Optional[int] = Field(default=None, primary_key=True)
    owner_user_id: int = Field(index=True)      # внешняя ссылка на User Service, без FK
    title: str = Field(max_length=120)
    description: str = ""
    price_minor: int = 0                        # цена в копейках, 0 — бесплатный
    currency: str = "RUB"
    status: str = "draft"                       # draft | published | rejected


class CourseCreate(SQLModel):
    owner_user_id: int
    title: str
    description: str = ""
    price_minor: int = 0
    currency: str = "RUB"


class CourseUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price_minor: Optional[int] = None
    status: Optional[str] = None


class Module(SQLModel, table=True):
    __tablename__ = "course_modules"

    module_id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(index=True)
    title: str = Field(max_length=120)
    position: int = 1


class Lesson(SQLModel, table=True):
    __tablename__ = "lessons"

    lesson_id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(index=True)
    module_id: int = Field(index=True)
    title: str = Field(max_length=120)
    content_url: str = ""
    duration_min: int = 0


class Enrollment(SQLModel, table=True):
    """Запись на курс. Уникальность (course_id, user_id) исключает повторную запись."""

    __tablename__ = "enrollments"

    enrollment_id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(index=True)
    user_id: int = Field(index=True)
    status: str = "pending"                    # pending | active | cancelled


class EnrollmentCreate(SQLModel):
    course_id: int
    user_id: int
    # реквизиты не сохраняются в БД курса: значение передаётся в Payment Service
    card_number: str = "4276 5000 1234 5678"
