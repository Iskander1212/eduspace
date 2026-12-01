"""Progress Service — прогресс обучения, завершение уроков, задания, тесты (UC-06, UC-09).

Таблицы course_progress, lesson_completions, quiz_attempts, assignments.
"""
from typing import Optional
from sqlmodel import SQLModel, Field


class CourseProgress(SQLModel, table=True):
    """Сводный прогресс студента по курсу. Уникален по (user_id, course_id)."""

    __tablename__ = "course_progress"

    progress_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    course_id: int = Field(index=True)
    completed_lessons: int = 0
    total_lessons: int = 0
    percent: float = 0.0


class LessonCompletion(SQLModel, table=True):
    """Факт завершения урока. Уникален по (user_id, lesson_id) — повтор не создаёт запись."""

    __tablename__ = "lesson_completions"

    completion_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    course_id: int = Field(index=True)
    lesson_id: int = Field(index=True)
    completed_at: str = ""


class Assignment(SQLModel, table=True):
    """Сдача задания. UC-06 включает отметку урока завершённым."""

    __tablename__ = "assignments"

    assignment_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    course_id: int = Field(index=True)
    lesson_id: int = Field(index=True)
    answer_text: str = ""
    file_url: str = ""
    status: str = "submitted"          # submitted | checked
    grade: Optional[int] = None
    comment: str = ""


class QuizAttempt(SQLModel, table=True):
    __tablename__ = "quiz_attempts"

    attempt_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    course_id: int = Field(index=True)
    score: int = 0
    passed: bool = False


class LessonDone(SQLModel):
    user_id: int
    course_id: int
    lesson_id: int
    total_lessons: int = 10


class AssignmentCreate(SQLModel):
    user_id: int
    course_id: int
    lesson_id: int
    answer_text: str = ""
    file_url: str = ""


class AssignmentCheck(SQLModel):
    grade: int
    comment: str = ""


class QuizResult(SQLModel):
    user_id: int
    course_id: int
    score: int
    passed: bool
