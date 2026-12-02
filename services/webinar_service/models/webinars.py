"""Webinar Service на MongoDB — вебинары и регистрация участников (UC-05).

В ЛР №1 этот контекст изначально проектировался под документную БД: список
участников attendees хранится вложенным массивом в документе вебинара.
"""
from datetime import datetime, timezone
from typing import List, Optional

from beanie import Document
from pydantic import BaseModel, Field


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Webinar(Document):
    course_id: str
    host_user_id: str
    title: str
    starts_at: str = ""
    ends_at: str = ""
    status: str = "planned"                 # planned | live | finished
    capacity: int = 100
    meeting_url: str = ""
    attendees: List[str] = []               # ObjectId зарегистрированных
    created_at: str = Field(default_factory=utc_now)

    class Settings:
        name = "webinars"


class WebinarUpdate(BaseModel):
    title: Optional[str] = None
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None
    capacity: Optional[int] = None
    meeting_url: Optional[str] = None


class JoinRequest(BaseModel):
    user_id: str
