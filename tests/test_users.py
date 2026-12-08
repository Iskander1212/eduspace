"""Тесты User Service: UC-02 (регистрация, вход, роли, правка профиля)."""
import pytest


@pytest.mark.asyncio
async def test_signup_creates_user(client_factory):
    async with client_factory("user") as client:
        response = await client.post("/user/signup", json={
            "email": "student@eduspace.ru", "password": "StrongPass1",
            "display_name": "Заманов Искандер"})
        assert response.status_code == 201
        body = response.json()
        assert body["message"] == "Пользователь зарегистрирован!"
        assert body["user_id"] == 1


@pytest.mark.asyncio
async def test_signup_duplicate_email_returns_409(client_factory):
    """Альтернативный поток A1: адрес уже занят."""
    async with client_factory("user") as client:
        payload = {"email": "dup@eduspace.ru", "password": "StrongPass1",
                   "display_name": "Первый"}
        first = await client.post("/user/signup", json=payload)
        second = await client.post("/user/signup", json=payload)
        assert first.status_code == 201
        assert second.status_code == 409
        assert second.json()["detail"] == "Пользователь уже существует!"


@pytest.mark.asyncio
async def test_signup_rejects_short_password(client_factory):
    async with client_factory("user") as client:
        response = await client.post("/user/signup", json={
            "email": "short@eduspace.ru", "password": "123",
            "display_name": "Короткий пароль"})
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_signin_ok_and_wrong_password(client_factory):
    async with client_factory("user") as client:
        await client.post("/user/signup", json={
            "email": "a@eduspace.ru", "password": "StrongPass1",
            "display_name": "Слушатель"})

        ok = await client.post("/user/signin", json={
            "email": "a@eduspace.ru", "password": "StrongPass1"})
        assert ok.status_code == 200
        assert ok.json()["roles"] == ["student"]

        bad = await client.post("/user/signin", json={
            "email": "a@eduspace.ru", "password": "WrongPass"})
        assert bad.status_code == 401

        missing = await client.post("/user/signin", json={
            "email": "nobody@eduspace.ru", "password": "StrongPass1"})
        assert missing.status_code == 404


@pytest.mark.asyncio
async def test_password_is_hashed_not_stored_raw(client_factory):
    """В базе лежит PBKDF2-хеш, а не исходный пароль."""
    async with client_factory("user") as client:
        await client.post("/user/signup", json={
            "email": "hash@eduspace.ru", "password": "StrongPass1",
            "display_name": "Проверка хеша"})
        user = (await client.get("/user/1")).json()
        assert user["password_hash"] != "StrongPass1"
        assert len(user["password_hash"]) == 64


@pytest.mark.asyncio
async def test_update_profile_and_assign_role(client_factory):
    async with client_factory("user") as client:
        await client.post("/user/signup", json={
            "email": "t@eduspace.ru", "password": "StrongPass1",
            "display_name": "Будущий преподаватель"})

        updated = await client.put("/user/edit/1", json={
            "display_name": "Заманов И. А."})
        assert updated.status_code == 200
        assert updated.json()["display_name"] == "Заманов И. А."

        role = await client.put("/user/roles/1?role=teacher")
        assert role.status_code == 200
        assert "teacher" in role.json()["roles"]

        unknown = await client.put("/user/roles/1?role=superuser")
        assert unknown.status_code == 422

        assert (await client.get("/user/999")).status_code == 404
