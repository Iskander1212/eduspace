"""Тесты Progress Service: UC-06 (завершение урока, задание), UC-09 (проверка)."""
import pytest


async def _complete(client, lesson_id, total=4, user=1, course=1):
    return await client.post("/progress/lesson/complete", json={
        "user_id": user, "course_id": course, "lesson_id": lesson_id,
        "total_lessons": total})


@pytest.mark.asyncio
async def test_complete_lesson_recalculates_percent(client_factory):
    async with client_factory("progress") as client:
        first = await _complete(client, 1)
        assert first.json()["percent"] == 25.0
        second = await _complete(client, 2)
        assert second.json()["percent"] == 50.0

        view = await client.get("/progress/1/1")
        assert view.json()["completed_lessons"] == 2
        assert view.json()["total_lessons"] == 4


@pytest.mark.asyncio
async def test_repeat_completion_is_idempotent(client_factory):
    """Повторная отметка урока не создаёт вторую запись lesson_completions."""
    async with client_factory("progress") as client:
        await _complete(client, 1)
        repeat = await _complete(client, 1)
        assert repeat.json()["percent"] == 25.0
        assert repeat.json()["message"] == "Урок уже отмечен как завершённый."


@pytest.mark.asyncio
async def test_submit_and_check_assignment(client_factory):
    """UC-06 + UC-09: сдача работы и её проверка преподавателем."""
    async with client_factory("progress") as client:
        submitted = await client.post("/progress/assignment/submit", json={
            "user_id": 1, "course_id": 1, "lesson_id": 3,
            "answer_text": "Ответ на задание 3"})
        assert submitted.status_code == 201
        assignment_id = submitted.json()["assignment_id"]

        listed = await client.get("/progress/assignments/1")
        assert len(listed.json()) == 1

        checked = await client.put(f"/progress/assignment/{assignment_id}/check",
                                   json={"grade": 90, "comment": "Хорошая работа"})
        assert checked.status_code == 200
        assert checked.json()["status"] == "checked"
        assert checked.json()["grade"] == 90


@pytest.mark.asyncio
async def test_grade_out_of_range_returns_422(client_factory):
    """Альтернативный поток A1 сценария UC-09."""
    async with client_factory("progress") as client:
        await client.post("/progress/assignment/submit", json={
            "user_id": 1, "course_id": 1, "lesson_id": 3})
        response = await client.put("/progress/assignment/1/check",
                                    json={"grade": 150})
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_oversized_file_returns_413(client_factory):
    """Альтернативный поток A1 сценария UC-06: файл больше 10 МБ."""
    async with client_factory("progress") as client:
        response = await client.post("/progress/assignment/submit", json={
            "user_id": 1, "course_id": 1, "lesson_id": 3,
            "file_url": "https://files.eduspace.ru/huge-report.pdf"})
        assert response.status_code == 413


@pytest.mark.asyncio
async def test_quiz_result_and_course_stats(client_factory):
    """UC-10: сводная статистика по курсу."""
    async with client_factory("progress") as client:
        quiz = await client.post("/progress/quiz/result", json={
            "user_id": 1, "course_id": 1, "score": 85, "passed": True})
        assert quiz.status_code == 200

        await _complete(client, 1)
        stats = await client.get("/progress/stats/1")
        assert stats.json()["course_id"] == 1
        assert stats.json()["students"] == 1
