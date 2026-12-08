"""Формы веб-интерфейса EduSpace.

Каждая форма объявляет метод класса as_form(), который собирает данные из
multipart-запроса (fastapi.Form). Одна и та же Pydantic-модель используется и
как тело REST-запроса, и как источник данных HTML-формы — см. отчёт, раздел 4.
"""
from fastapi import Form
from sqlmodel import SQLModel


class SignUpForm(SQLModel):
    """Регистрация (браузерная форма /ui/signup)."""

    email: str
    password: str
    display_name: str
    role: str = "student"

    @classmethod
    def as_form(cls, email: str = Form(...), password: str = Form(...),
                display_name: str = Form(...),
                role: str = Form("student")) -> "SignUpForm":
        return cls(email=email, password=password,
                   display_name=display_name, role=role)


class SignInForm(SQLModel):
    """Вход (браузерная форма /ui/signin)."""

    email: str
    password: str

    @classmethod
    def as_form(cls, email: str = Form(...),
                password: str = Form(...)) -> "SignInForm":
        return cls(email=email, password=password)


class CourseForm(SQLModel):
    """Создание курса преподавателем (/ui/courses/new)."""

    owner_user_id: int
    title: str
    description: str = ""
    price_minor: int = 0

    @classmethod
    def as_form(cls, owner_user_id: int = Form(...), title: str = Form(...),
                description: str = Form(""),
                price_minor: int = Form(0)) -> "CourseForm":
        return cls(owner_user_id=owner_user_id, title=title,
                   description=description, price_minor=price_minor)


class EnrollForm(SQLModel):
    """Запись на курс с оплатой картой (/ui/enroll)."""

    course_id: int
    user_id: int
    card_number: str

    @classmethod
    def as_form(cls, course_id: int = Form(...), user_id: int = Form(...),
                card_number: str = Form("4276 5000 1234 5678")) -> "EnrollForm":
        return cls(course_id=course_id, user_id=user_id,
                   card_number=card_number)
