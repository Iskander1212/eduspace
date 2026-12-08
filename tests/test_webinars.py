"""Тесты Webinar Service: UC-05 (участие), UC-08 (проведение)."""
import pytest


async def _webinar(client, capacity=2):
    return await client.post("/webinar/new", json={
        "course_id": 1, "host_user_id": 2, "title": "Вебинар по Docker",
        "starts_at": "2026-11-20T18:00:00", "ends_at": "2026-11-20T19:30:00",
        "capacity": capacity})


@pytest.mark.asyncio
async def test_create_webinar_requires_title_and_date(client_factory):
    async with client_factory("webinar") as client:
        bad = await client.post("/webinar/new", json={
            "course_id": 1, "host_user_id": 2, "title": " ", "starts_at": ""})
        assert bad.status_code == 422

        ok = await _webinar(client)
        assert ok.status_code == 201
        assert ok.json()["webinar_id"] == 1


@pytest.mark.asyncio
async def test_register_twice_is_idempotent(client_factory):
    """Повторная регистрация не создаёт второго участника."""
    async with client_factory("webinar") as client:
        await _webinar(client)
        first = await client.post("/webinar/1/register", json={"user_id": 1})
        assert first.json()["free_slots"] == 1

        second = await client.post("/webinar/1/register", json={"user_id": 1})
        assert second.json()["registration"] == "duplicate"
        assert len((await client.get("/webinar/1")).json()["attendees"]) == 1


@pytest.mark.asyncio
async def test_register_when_full_returns_409(client_factory):
    """Альтернативный поток: свободных мест нет."""
    async with client_factory("webinar") as client:
        await _webinar(client, capacity=1)
        assert (await client.post("/webinar/1/register",
                                  json={"user_id": 1})).status_code == 200
        full = await client.post("/webinar/1/register", json={"user_id": 2})
        assert full.status_code == 409


@pytest.mark.asyncio
async def test_broadcast_lifecycle(client_factory):
    """UC-08: запуск трансляции меняет статус и выдаёт ссылку; вход — только live."""
    async with client_factory("webinar") as client:
        await _webinar(client)
        await client.post("/webinar/1/register", json={"user_id": 1})

        too_early = await client.post("/webinar/1/join", json={"user_id": 1})
        assert too_early.status_code == 409

        started = await client.post("/webinar/1/start")
        assert started.status_code == 200
        assert started.json()["meeting_url"].endswith("/w/1")

        again = await client.post("/webinar/1/start")
        assert again.status_code == 409

        joined = await client.post("/webinar/1/join", json={"user_id": 1})
        assert joined.status_code == 200

        finished = await client.post("/webinar/1/finish")
        assert finished.json()["message"] == "Вебинар завершён."
        assert (await client.get("/webinar/1")).json()["status"] == "finished"


@pytest.mark.asyncio
async def test_join_requires_registration(client_factory):
    async with client_factory("webinar") as client:
        await _webinar(client)
        await client.post("/webinar/1/start")
        response = await client.post("/webinar/1/join", json={"user_id": 5})
        assert response.status_code == 403


@pytest.mark.asyncio
async def test_schedule_and_update(client_factory):
    async with client_factory("webinar") as client:
        await _webinar(client)
        schedule = await client.get("/webinar/")
        assert len(schedule.json()) == 1

        updated = await client.put("/webinar/edit/1", json={"capacity": 50})
        assert updated.json()["capacity"] == 50

        assert (await client.get("/webinar/99")).status_code == 404
