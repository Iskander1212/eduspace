"""Course Service на MongoDB — каталог курсов (UC-01, UC-03, UC-07).

Уроки и записанные слушатели хранятся не в отдельных таблицах, а вложенными
списками внутри документа курса — это главное отличие документной модели
от реляционной схемы из ЛР №2.
"""
from datetime import datetime, timezone
from typing import List, Optional

from beanie import Document
from pydantic import BaseModel, Field


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class LessonItem(BaseModel):
    title: str
    content_url: str = ""
    position: int = 1


class Course(Document):
    owner_user_id: str                      # ObjectId пользователя-автора
    title: str
    description: str = ""
    price_minor: int = 0                    # цена в копейках, 0 — бесплатный
    currency: str = "RUB"
    status: str = "draft"                   # draft | published
    lessons: List[LessonItem] = []
    enrolled_users: List[str] = []          # ObjectId записанных студентов
    created_at: str = Field(default_factory=utc_now)

    class Settings:
        name = "courses"


class CourseUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    price_minor: Optional[int] = None
    status: Optional[str] = None


class EnrollRequest(BaseModel):
    user_id: str
