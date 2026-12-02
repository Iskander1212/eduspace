"""Маршруты Course Service (MongoDB).

Вложенные списки lessons и enrolled_users изменяются через метод save()
документа: полностью повторяется логика ЛР №2, но без отдельных таблиц.
"""
from typing import List, Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException

from services.course_service.database.connection import Database
from services.course_service.models.courses import (
    Course, CourseUpdate, EnrollRequest, LessonItem,
)

course_router = APIRouter(tags=["Course Service (MongoDB)"])
course_database = Database(Course)


@course_router.post("/new", status_code=201)
async def create_course(new_course: Course) -> dict:
    await course_database.save(new_course)
    return {"message": "Курс сохранён в MongoDB!", "course_id": str(new_course.id)}


@course_router.get("/", response_model=List[Course])
async def retrieve_catalog(q: Optional[str] = None) -> List[Course]:
    """Каталог курсов с необязательным поиском по названию (UC-01)."""
    courses = await course_database.get_all()
    if q:
        courses = [c for c in courses if q.lower() in c.title.lower()]
    return courses


@course_router.get("/{id}", response_model=Course)
async def retrieve_course(id: PydanticObjectId) -> Course:
    course = await course_database.get(id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс не найден в MongoDB.")
    return course


@course_router.put("/edit/{id}", response_model=Course)
async def update_course(id: PydanticObjectId, body: CourseUpdate) -> Course:
    updated = await course_database.update(id, body)
    if not updated:
        raise HTTPException(status_code=404, detail="Курс не найден в MongoDB.")
    return updated


@course_router.post("/{id}/lessons", response_model=Course)
async def add_lesson(id: PydanticObjectId, lesson: LessonItem) -> Course:
    """Добавление урока вложенным элементом документа."""
    course = await course_database.get(id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс не найден в MongoDB.")
    course.lessons.append(lesson)
    await course.save()
    return course


@course_router.post("/{id}/enroll")
async def enroll_student(id: PydanticObjectId, req: EnrollRequest) -> dict:
    """Запись на курс: A1 — повторная запись запрещена (409)."""
    course = await course_database.get(id)
    if not course:
        raise HTTPException(status_code=404, detail="Курс не найден в MongoDB.")
    if req.user_id in course.enrolled_users:
        raise HTTPException(status_code=409, detail="Студент уже записан на этот курс.")
    course.enrolled_users.append(req.user_id)
    await course.save()
    return {"message": "Студент записан на курс в MongoDB!", "course_id": str(course.id)}


@course_router.delete("/delete/{id}")
async def delete_course(id: PydanticObjectId) -> dict:
    if not await course_database.delete(id):
        raise HTTPException(status_code=404, detail="Курс не найден в MongoDB.")
    return {"message": "Курс успешно удалён из MongoDB."}
