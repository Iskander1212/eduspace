from typing import List, Optional
from pydantic import BaseModel
from sqlmodel import SQLModel, Field, Column, JSON

class Attendee(BaseModel):
    user_id: int
    registered_at: str
    status: str = "registered"

class Webinar(SQLModel, table=True):
    __tablename__ = "webinars"
    webinar_id: Optional[int] = Field(default=None, primary_key=True)
    course_id: int = Field(index=True)
    host_user_id: int = Field(index=True)
    title: str = Field(max_length=200)
    starts_at: str
    ends_at: str
    status: str = Field(default="scheduled", max_length=32)
    capacity: int = Field(default=100)
    meeting_url: str = Field(default="", max_length=500)
    attendees: List[dict] = Field(default_factory=list, sa_column=Column(JSON))
