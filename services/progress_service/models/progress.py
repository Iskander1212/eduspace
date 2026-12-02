"""Progress Service на MongoDB — прогресс, задания, тесты (UC-06, UC-09, UC-10).

Один документ progress описывает продвижение студента по курсу: список
завершённых уроков хранится внутри документа, поэтому повторное завершение
урока не создаёт дубликат (проверка по массиву completed_lessons).
Задания и попытки тестов — отдельные коллекции.
"""
from datetime import datetime, timezone
from typing import List, Optional

from beanie import Document
from pydantic import BaseModel, Field


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class CourseProgress(Document):
    user_id: str
    course_id: str
    completed_lessons: List[str] = []       # ObjectId завершённых уроков
    total_lessons: int = 0
    percent: float = 0.0
    updated_at: str = Field(default_factory=utc_now)

    class Settings:
        name = "course_progress"


class Assignment(Document):
    user_id: str
    course_id: str
    lesson_id: str
    answer_text: str = ""
    file_url: str = ""
    status: str = "submitted"               # submitted | checked
    grade: Optional[int] = None
    comment: str = ""
    created_at: str = Field(default_factory=utc_now)

    class Settings:
        name = "assignments"


class QuizAttempt(Document):
    user_id: str
    course_id: str
    score: int = 0
    passed: bool = False
    created_at: str = Field(default_factory=utc_now)

    class Settings:
        name = "quiz_attempts"


class LessonDone(BaseModel):
    user_id: str
    course_id: str
    lesson_id: str
    total_lessons: int = 4


class AssignmentCreate(BaseModel):
    user_id: str
    course_id: str
    lesson_id: str
    answer_text: str = ""
    file_url: str = ""


class AssignmentCheck(BaseModel):
    grade: int
    comment: str = ""


class QuizResult(BaseModel):
    user_id: str
    course_id: str
    score: int
    passed: bool
