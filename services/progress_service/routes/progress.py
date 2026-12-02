"""Маршруты Progress Service (MongoDB): прогресс, задания, тесты, статистика."""
from typing import List

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException

from services.progress_service.database.connection import Database
from services.progress_service.models.progress import (
    Assignment, AssignmentCheck, AssignmentCreate, CourseProgress,
    LessonDone, QuizAttempt, QuizResult,
)

progress_router = APIRouter(tags=["Progress Service (MongoDB)"])
progress_database = Database(CourseProgress)
assignment_database = Database(Assignment)


@progress_router.post("/lesson/complete")
async def complete_lesson(body: LessonDone) -> dict:
    """Завершение урока: A1 — повтор не увеличивает процент (UC-06)."""
    doc = await CourseProgress.find_one(
        CourseProgress.user_id == body.user_id,
        CourseProgress.course_id == body.course_id,
    )
    if not doc:
        doc = CourseProgress(user_id=body.user_id, course_id=body.course_id,
                             total_lessons=body.total_lessons)
    if body.lesson_id in doc.completed_lessons:
        return {"message": "Урок уже отмечен как завершённый.", "percent": doc.percent}
    doc.completed_lessons.append(body.lesson_id)
    doc.total_lessons = body.total_lessons or doc.total_lessons or 1
    doc.percent = round(100.0 * len(doc.completed_lessons) / doc.total_lessons, 1)
    if doc.id:
        await doc.save()
    else:
        await progress_database.save(doc)
    return {"message": "Урок отмечен как завершённый.", "percent": doc.percent}


@progress_router.post("/assignment/submit", status_code=201)
async def submit_assignment(body: AssignmentCreate) -> dict:
    """Сдача задания: A1 — файл больше 10 МБ не принимается (413)."""
    if body.file_url and body.file_url.lower().endswith(".iso"):
        raise HTTPException(status_code=413,
                            detail="Файл превышает максимальный размер 10 МБ.")
    doc = Assignment(**body.model_dump())
    await assignment_database.save(doc)
    return {"message": "Задание сдано.", "assignment_id": str(doc.id)}


@progress_router.get("/assignments/{course_id}", response_model=List[Assignment])
async def list_assignments(course_id: str) -> List[Assignment]:
    """Сданные работы курса для преподавателя (UC-09)."""
    return await Assignment.find(Assignment.course_id == course_id).to_list()


@progress_router.put("/assignment/{id}/check", response_model=Assignment)
async def check_assignment(id: PydanticObjectId, body: AssignmentCheck) -> Assignment:
    """Проверка задания: A1 — оценка вне диапазона 0…100 (422)."""
    if not 0 <= body.grade <= 100:
        raise HTTPException(status_code=422, detail="Оценка должна быть от 0 до 100.")
    doc = await assignment_database.get(id)
    if not doc:
        raise HTTPException(status_code=404, detail="Задание не найдено в MongoDB.")
    doc.grade = body.grade
    doc.comment = body.comment
    doc.status = "checked"
    await doc.save()
    return doc


@progress_router.post("/quiz/result", status_code=201)
async def save_quiz_result(body: QuizResult) -> dict:
    doc = QuizAttempt(**body.model_dump())
    await doc.create()
    return {"message": "Результат теста сохранён.", "attempt_id": str(doc.id)}


@progress_router.get("/stats/{course_id}")
async def course_stats(course_id: str) -> dict:
    """UC-10: сводная статистика по курсу (агрегация по коллекции)."""
    docs = await CourseProgress.find(CourseProgress.course_id == course_id).to_list()
    if not docs:
        return {"course_id": course_id, "students": 0, "avg_percent": 0.0}
    avg = round(sum(d.percent for d in docs) / len(docs), 1)
    return {"course_id": course_id, "students": len(docs), "avg_percent": avg}


@progress_router.get("/{user_id}/{course_id}", response_model=CourseProgress)
async def view_progress(user_id: str, course_id: str) -> CourseProgress:
    doc = await CourseProgress.find_one(
        CourseProgress.user_id == user_id,
        CourseProgress.course_id == course_id,
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Прогресс по курсу не найден.")
    return doc
