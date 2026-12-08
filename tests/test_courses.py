"""Тесты Course Service: UC-01 (каталог), UC-03 (запись), UC-07 (создание), UC-10."""
import pytest


async def _course(client, title="Сетевые технологии", price=0):
    return await client.post("/course/new", json={
        "owner_user_id": 2, "title": title,
        "description": "Курс для проверки", "price_minor": price})


@pytest.mark.asyncio
async def test_create_course_starts_as_draft(client_factory):
    """UC-07: созданный курс ещё не виден в каталоге — статус draft."""
    async with client_factory("course") as client:
        created = await _course(client)
        assert created.status_code == 201
        assert created.json()["course_id"] == 1

        catalog = await client.get("/course/")
        assert catalog.status_code == 200
        assert catalog.json() == []


@pytest.mark.asyncio
async def test_create_course_requires_title(client_factory):
    """Альтернативный поток A1: пустое название — 422, запись не создаётся."""
    async with client_factory("course") as client:
        response = await client.post("/course/new", json={
            "owner_user_id": 2, "title": "   "})
        assert response.status_code == 422
        assert (await client.get("/course/")).json() == []


@pytest.mark.asyncio
async def test_publish_makes_course_visible(client_factory):
    """UC-10: публикация переводит курс в published и он попадает в каталог."""
    async with client_factory("course") as client:
        await _course(client)
        published = await client.put("/course/publish/1")
        assert published.status_code == 200
        assert published.json()["status"] == "published"

        catalog = await client.get("/course/")
        assert [c["title"] for c in catalog.json()] == ["Сетевые технологии"]


@pytest.mark.asyncio
async def test_catalog_filters_by_search_and_price(client_factory):
    """UC-01: фильтры search и max_price."""
    async with client_factory("course") as client:
        await _course(client, "Python для начинающих", price=0)
        await _course(client, "Python: продвинутый уровень", price=499000)
        await _course(client, "Сетевые технологии", price=199000)
        for cid in (1, 2, 3):
            await client.put(f"/course/publish/{cid}")

        by_name = await client.get("/course/?search=Python")
        assert len(by_name.json()) == 2

        cheap = await client.get("/course/?max_price=200000")
        titles = sorted(c["title"] for c in cheap.json())
        assert titles == ["Python для начинающих", "Сетевые технологии"]

        empty = await client.get("/course/?search=Квантовая механика")
        assert empty.json() == []


@pytest.mark.asyncio
async def test_add_module_and_read_lessons(client_factory):
    async with client_factory("course") as client:
        await _course(client)
        module = await client.post("/course/1/module?title=Введение&position=1")
        assert module.status_code == 200
        assert module.json()["module_id"] == 1

        lessons = await client.get("/course/1/lessons")
        assert lessons.status_code == 200
        assert lessons.json() == []

        missing = await client.post("/course/99/module?title=Нет курса")
        assert missing.status_code == 404


@pytest.mark.asyncio
async def test_enroll_free_course_activates_immediately(client_factory):
    """UC-03: для бесплатного курса запись сразу active, оплата не вызывается."""
    async with client_factory("course") as client:
        await _course(client, price=0)
        enrolled = await client.post("/course/enroll",
                                     json={"course_id": 1, "user_id": 1})
        assert enrolled.status_code == 201
        body = enrolled.json()
        assert body["payment"] is None
        assert "активна" in body["message"]


@pytest.mark.asyncio
async def test_enroll_twice_returns_409(client_factory):
    """Альтернативный поток: повторная запись на тот же курс запрещена."""
    async with client_factory("course") as client:
        await _course(client, price=0)
        await client.post("/course/enroll", json={"course_id": 1, "user_id": 1})
        again = await client.post("/course/enroll",
                                  json={"course_id": 1, "user_id": 1})
        assert again.status_code == 409


@pytest.mark.asyncio
async def test_enroll_unknown_course_returns_404(client_factory):
    async with client_factory("course") as client:
        response = await client.post("/course/enroll",
                                     json={"course_id": 42, "user_id": 1})
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_cancel_and_activate_enrollment(client_factory):
    async with client_factory("course") as client:
        await _course(client, price=0)
        enrollment_id = (await client.post(
            "/course/enroll", json={"course_id": 1, "user_id": 7})).json()["enrollment_id"]

        cancelled = await client.delete(f"/course/enroll/{enrollment_id}")
        assert cancelled.status_code == 200
        assert cancelled.json()["message"] == "Запись отменена."

        activated = await client.put(f"/course/enroll/{enrollment_id}/activate")
        assert activated.json()["status"] == "active"

        assert (await client.delete("/course/enroll/999")).status_code == 404


@pytest.mark.asyncio
async def test_add_lesson_requires_existing_module(client_factory):
    """UC-07: урок добавляется только в модуль этого же курса (иначе 404)."""
    async with client_factory("course") as client:
        await _course(client)
        await client.post("/course/1/module?title=Основы сетей&position=1")

        ok = await client.post("/course/1/lesson?title=Модель OSI&module_id=1"
                               "&duration_min=25")
        assert ok.status_code == 201
        assert ok.json()["lesson_id"] == 1

        wrong_module = await client.post("/course/1/lesson?title=Урок&module_id=99")
        assert wrong_module.status_code == 404

        missing_course = await client.post("/course/99/lesson?title=Урок&module_id=1")
        assert missing_course.status_code == 404

        lessons = (await client.get("/course/1/lessons")).json()
        assert [l["title"] for l in lessons] == ["Модель OSI"]
