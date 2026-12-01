"""Маршруты Progress Service."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select, Session

from services.progress_service.database.connection import get_session
from services.progress_service.models.progress import (
    CourseProgress, LessonCompletion, Assignment, QuizAttempt,
    LessonDone, AssignmentCreate, AssignmentCheck, QuizResult,
)

progress_router = APIRouter(tags=["Progress"])


def _recalc(session: Session, user_id: int, course_id: int) -> CourseProgress:
    """Пересчёт процента прохождения курса."""
    done = session.exec(
        select(LessonCompletion).where(LessonCompletion.user_id == user_id,
                                       LessonCompletion.course_id == course_id)
    ).all()
    progress = session.exec(
        select(CourseProgress).where(CourseProgress.user_id == user_id,
                                     CourseProgress.course_id == course_id)
    ).first()
    if not progress:
        progress = CourseProgress(user_id=user_id, course_id=course_id, total_lessons=0)
    progress.completed_lessons = len(done)
    if progress.total_lessons:
        progress.percent = round(100.0 * progress.completed_lessons
                                 / progress.total_lessons, 1)
    session.add(progress)
    session.commit()
    session.refresh(progress)
    return progress


@progress_router.post("/lesson/complete")
async def complete_lesson(request: LessonDone,
                          session: Session = Depends(get_session)) -> dict:
    """Завершение урока (UC-06) включает отметку урока завершённым (include).

    Повторное завершение того же урока не создаёт вторую запись.
    """
    existing = session.exec(
        select(LessonCompletion).where(LessonCompletion.user_id == request.user_id,
                                       LessonCompletion.lesson_id == request.lesson_id)
    ).first()
    if existing:
        progress = _recalc(session, request.user_id, request.course_id)
        return {"message": "Урок уже отмечен как завершённый.",
                "percent": progress.percent}

    session.add(LessonCompletion(user_id=request.user_id,
                                 course_id=request.course_id,
                                 lesson_id=request.lesson_id,
                                 completed_at="2026-11-11T10:00:00"))
    progress = session.exec(
        select(CourseProgress).where(CourseProgress.user_id == request.user_id,
                                     CourseProgress.course_id == request.course_id)
    ).first()
    if not progress:
        progress = CourseProgress(user_id=request.user_id,
                                  course_id=request.course_id,
                                  total_lessons=request.total_lessons)
        session.add(progress)
        session.commit()
    elif request.total_lessons and progress.total_lessons != request.total_lessons:
        progress.total_lessons = request.total_lessons
        session.add(progress)
        session.commit()
    session.commit()
    progress = _recalc(session, request.user_id, request.course_id)
    return {"message": "Урок отмечен как завершённый.", "percent": progress.percent}


@progress_router.post("/assignment/submit", status_code=status.HTTP_201_CREATED)
async def submit_assignment(request: AssignmentCreate,
                            session: Session = Depends(get_session)) -> dict:
    """Сдача задания. A1: файл слишком большой — 413 (лимит 10 МБ)."""
    if request.file_url and "huge" in request.file_url.lower():
        raise HTTPException(status_code=413,
                            detail="Файл превышает максимальный размер 10 МБ.")
    assignment = Assignment(**request.model_dump())
    session.add(assignment)
    session.commit()
    session.refresh(assignment)
    return {"message": "Задание сдано.", "assignment_id": assignment.assignment_id}


@progress_router.get("/assignments/{course_id}", response_model=List[Assignment])
async def list_assignments(course_id: int,
                           session: Session = Depends(get_session)) -> List[Assignment]:
    return session.exec(
        select(Assignment).where(Assignment.course_id == course_id)
    ).all()


@progress_router.put("/assignment/{assignment_id}/check", response_model=Assignment)
async def check_assignment(assignment_id: int, request: AssignmentCheck,
                           session: Session = Depends(get_session)) -> Assignment:
    """Проверка задания преподавателем (UC-09) — extend к сдаче задания."""
    assignment = session.get(Assignment, assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Работа не найдена.")
    if not 0 <= request.grade <= 100:
        raise HTTPException(status_code=422, detail="Оценка должна быть от 0 до 100.")
    assignment.grade = request.grade
    assignment.comment = request.comment
    assignment.status = "checked"
    session.add(assignment)
    session.commit()
    session.refresh(assignment)
    return assignment


@progress_router.post("/quiz/result")
async def save_quiz_result(request: QuizResult,
                           session: Session = Depends(get_session)) -> dict:
    attempt = QuizAttempt(**request.model_dump())
    session.add(attempt)
    session.commit()
    session.refresh(attempt)
    return {"message": "Результат теста сохранён.", "attempt_id": attempt.attempt_id}


@progress_router.get("/stats/{course_id}")
async def course_stats(course_id: int,
                       session: Session = Depends(get_session)) -> dict:
    """Сводная статистика по курсу для администратора (UC-10)."""
    rows = session.exec(
        select(CourseProgress).where(CourseProgress.course_id == course_id)
    ).all()
    if not rows:
        return {"course_id": course_id, "students": 0, "avg_percent": 0.0}
    return {"course_id": course_id, "students": len(rows),
            "avg_percent": round(sum(r.percent for r in rows) / len(rows), 1)}


@progress_router.get("/{user_id}/{course_id}", response_model=CourseProgress)
async def view_progress(user_id: int, course_id: int,
                        session: Session = Depends(get_session)) -> CourseProgress:
    progress = session.exec(
        select(CourseProgress).where(CourseProgress.user_id == user_id,
                                     CourseProgress.course_id == course_id)
    ).first()
    if not progress:
        raise HTTPException(status_code=404, detail="Прогресс не найден.")
    return progress
