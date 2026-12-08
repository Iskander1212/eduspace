"""Маршруты Course Service: каталог (UC-01), карточка, запись (UC-03), создание (UC-07)."""
import os
from typing import List

import httpx
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel import select, Session

from services.course_service.database.connection import get_session
from services.course_service.models.courses import (
    Course, CourseCreate, CourseUpdate, Module, Lesson, Enrollment, EnrollmentCreate,
)

course_router = APIRouter(tags=["Courses"])

PAYMENT_URL = os.getenv("PAYMENT_URL", "http://127.0.0.1:8004")   # Payment Service
USER_URL = os.getenv("USER_URL", "http://127.0.0.1:8001")         # User Service

# Один переиспользуемый HTTP-клиент: соединения не создаются на каждый запрос.
# В тестах подменяется транспортом ASGITransport — сеть не задействуется.
CLIENT = httpx.AsyncClient(timeout=5.0)


@course_router.post("/new", status_code=status.HTTP_201_CREATED)
async def create_course(new_course: CourseCreate,
                        session: Session = Depends(get_session)) -> dict:
    """UC-07. A1: не заполнены обязательные поля (422)."""
    if not new_course.title.strip():
        raise HTTPException(status_code=422, detail="Не заполнено название курса.")
    course = Course(**new_course.model_dump())
    session.add(course)
    session.commit()
    session.refresh(course)
    return {"message": "Курс создан и отправлен на модерацию.",
            "course_id": course.course_id}


@course_router.get("/", response_model=List[Course])
async def retrieve_catalog(
        session: Session = Depends(get_session),
        search: str = Query(default="", description="Поиск по названию"),
        max_price: int = Query(default=-1, description="Верхняя граница цены в копейках"),
) -> List[Course]:
    """UC-01. A1: ничего не найдено — возвращается пустой список."""
    statement = select(Course).where(Course.status == "published")
    if search:
        statement = statement.where(Course.title.contains(search))
    if max_price >= 0:
        statement = statement.where(Course.price_minor <= max_price)
    return session.exec(statement).all()


@course_router.get("/{course_id}", response_model=Course)
async def retrieve_course(course_id: int,
                          session: Session = Depends(get_session)) -> Course:
    """Карточка курса (extend к просмотру каталога)."""
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс не найден.")
    return course


@course_router.get("/{course_id}/lessons", response_model=List[Lesson])
async def retrieve_lessons(course_id: int,
                           session: Session = Depends(get_session)) -> List[Lesson]:
    return session.exec(select(Lesson).where(Lesson.course_id == course_id)).all()


@course_router.post("/{course_id}/module")
async def add_module(course_id: int, title: str, position: int = 1,
                     session: Session = Depends(get_session)) -> dict:
    if not session.get(Course, course_id):
        raise HTTPException(status_code=404, detail="Курс не найден.")
    module = Module(course_id=course_id, title=title, position=position)
    session.add(module)
    session.commit()
    session.refresh(module)
    return {"message": "Модуль добавлен.", "module_id": module.module_id}


@course_router.post("/{course_id}/lesson", status_code=status.HTTP_201_CREATED)
async def add_lesson(course_id: int, title: str, module_id: int,
                     duration_min: int = 0, content_url: str = "",
                     session: Session = Depends(get_session)) -> dict:
    """Наполнение курса учебным материалом (UC-07: автор добавляет уроки).

    A1: модуль не принадлежит курсу — 404, урок не создаётся.
    """
    if not session.get(Course, course_id):
        raise HTTPException(status_code=404, detail="Курс не найден.")
    module = session.get(Module, module_id)
    if not module or module.course_id != course_id:
        raise HTTPException(status_code=404,
                            detail="Модуль не найден в этом курсе.")
    lesson = Lesson(course_id=course_id, module_id=module_id, title=title,
                    duration_min=duration_min, content_url=content_url)
    session.add(lesson)
    session.commit()
    session.refresh(lesson)
    return {"message": "Урок добавлен.", "lesson_id": lesson.lesson_id}


@course_router.put("/publish/{course_id}", response_model=Course)
async def publish_course(course_id: int,
                         session: Session = Depends(get_session)) -> Course:
    """UC-10: результат модерации — публикация или отклонение."""
    course = session.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс не найден.")
    course.status = "published"
    session.add(course)
    session.commit()
    session.refresh(course)
    return course


@course_router.post("/enroll", status_code=status.HTTP_201_CREATED)
async def enroll_on_course(request: EnrollmentCreate,
                           session: Session = Depends(get_session)) -> dict:
    """UC-03: запись на курс.

    Платный курс включает вызов UC-04 в Payment Service (include).
    A1: оплата не прошла — запись остаётся в статусе cancelled и не активируется.
    """
    course = session.get(Course, request.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс не найден.")

    exists = session.exec(
        select(Enrollment).where(Enrollment.course_id == request.course_id,
                                 Enrollment.user_id == request.user_id)
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="Вы уже записаны на этот курс.")

    enrollment = Enrollment(course_id=course.course_id, user_id=request.user_id,
                            status="pending")
    session.add(enrollment)
    session.commit()
    session.refresh(enrollment)

    if course.price_minor == 0:
        enrollment.status = "active"
        session.add(enrollment)
        session.commit()
        return {"message": "Запись на бесплатный курс активна.",
                "enrollment_id": enrollment.enrollment_id,
                "payment": None}

    order_id = f"order-{enrollment.enrollment_id}"
    try:
        response = await CLIENT.post(f"{PAYMENT_URL}/payment/create", json={
            "user_id": request.user_id,
            "order_id": order_id,
            "amount_minor": course.price_minor,
            "currency": course.currency,
            "card_number": request.card_number,
        })
    except httpx.HTTPError:
        raise HTTPException(status_code=503,
                            detail="Payment Service недоступен, попробуйте позже.")

    if response.status_code >= 400:
        enrollment.status = "cancelled"
        session.add(enrollment)
        session.commit()
        raise HTTPException(status_code=402,
                            detail="Оплата не прошла, запись не активирована.")

    return {"message": "Запись создана, ожидается подтверждение оплаты.",
            "enrollment_id": enrollment.enrollment_id,
            "payment": response.json()}


@course_router.put("/enroll/{enrollment_id}/activate", response_model=Enrollment)
async def activate_enrollment(enrollment_id: int,
                              session: Session = Depends(get_session)) -> Enrollment:
    """Обработчик события PaymentSucceeded: активирует запись."""
    enrollment = session.get(Enrollment, enrollment_id)
    if not enrollment:
        raise HTTPException(status_code=404, detail="Запись не найдена.")
    enrollment.status = "active"
    session.add(enrollment)
    session.commit()
    session.refresh(enrollment)
    return enrollment


@course_router.delete("/enroll/{enrollment_id}")
async def cancel_enrollment(enrollment_id: int,
                            session: Session = Depends(get_session)) -> dict:
    enrollment = session.get(Enrollment, enrollment_id)
    if not enrollment:
        raise HTTPException(status_code=404, detail="Запись не найдена.")
    enrollment.status = "cancelled"
    session.add(enrollment)
    session.commit()
    return {"message": "Запись отменена."}
