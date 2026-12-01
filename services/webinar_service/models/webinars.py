"""Webinar Service — вебинары и регистрация участников (UC-05, UC-08).

В ЛР №1 для этого сервиса выбрана MongoDB: документ вебинара хранит участников
вложенным массивом. Здесь та же логика воспроизведена на SQLModel — массив
attendees сериализуется в JSON-колонку.
"""
from typing import Optional, List
from sqlmodel import SQLModel, Field, Column, JSON


class Webinar(SQLModel, table=True):
    __tablename__ = "webinars"

    webinar_id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(index=True)          # внешняя ссылка на Course Service
    host_user_id: int = Field(index=True)       # внешняя ссылка на User Service
    title: str = Field(max_length=120)
    starts_at: str = ""                         # ISO-8601
    ends_at: str = ""
    status: str = "planned"                     # planned | live | finished
    capacity: int = 100
    meeting_url: str = ""
    attendees: List[dict] = Field(default_factory=list,
                                  sa_column=Column(JSON))


class WebinarCreate(SQLModel):
    course_id: int
    host_user_id: int
    title: str
    starts_at: str
    ends_at: str = ""
    capacity: int = 100


class WebinarUpdate(SQLModel):
    title: Optional[str] = None
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None
    capacity: Optional[int] = None
    meeting_url: Optional[str] = None


class RegistrationRequest(SQLModel):
    user_id: int
