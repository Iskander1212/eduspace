from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import UniqueConstraint
from sqlmodel import SQLModel, Field

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

class CourseProgress(SQLModel, table=True):
    __tablename__ = "course_progress"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_progress_user_course"),)
    progress_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    course_id: int = Field(index=True)
    completed_percent: int = Field(default=0, ge=0, le=100)
    updated_at: str = Field(default_factory=utc_now_iso)

class LessonCompletion(SQLModel, table=True):
    __tablename__ = "lesson_completions"
    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_completion_user_lesson"),)
    completion_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    lesson_id: int = Field(index=True)
    submission_url: Optional[str] = Field(default=None, max_length=500)
    grade: Optional[int] = Field(default=None, ge=0, le=100)
    completed_at: str = Field(default_factory=utc_now_iso)

class QuizAttempt(SQLModel, table=True):
    __tablename__ = "quiz_attempts"
    attempt_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    lesson_id: int = Field(index=True)
    score: int = Field(ge=0, le=100)
    passed: bool = Field(default=False)
    attempted_at: str = Field(default_factory=utc_now_iso)
