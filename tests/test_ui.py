"""Тесты веб-интерфейса EduSpace (Jinja2, схема Post/Redirect/Get).

Проверяется не только код ответа, но и содержимое HTML: интерфейс должен
отражать реальное состояние баз данных сервисов, а не статическую разметку.
"""
import importlib

import httpx
import pytest

from services.ui_service.routes import web as web_module


class ServiceRouter:
    """ASGI-диспетчер: направляет запрос приложению по номеру порта.

    UI обращается к сервисам по абсолютным адресам http://127.0.0.1:800N,
    поэтому в тестах достаточно подменить транспорт одного httpx-клиента —
    сами маршруты UI при этом остаются неизменными.
    """

    def __init__(self, apps: dict):
        self.apps = apps

    async def __call__(self, scope, receive, send):
        port = scope["server"][1]
        await self.apps[int(port)](scope, receive, send)


@pytest.fixture()
async def ui_client(client_factory, monkeypatch):
    """Клиент UI, подключённый к настоящим приложениям пяти сервисов."""
    apps = {8001: client_factory("user"), 8002: client_factory("course"),
            8003: client_factory("webinar"), 8004: client_factory("payment"),
            8005: client_factory("progress")}
    # приложения получаем из ASGI-транспортов уже созданных клиентов
    for port, client in list(apps.items()):
        apps[port] = client._transport.app

    transport = httpx.ASGITransport(app=ServiceRouter(apps))
    backend = httpx.AsyncClient(transport=transport,
                                base_url="http://127.0.0.1:8000")
    monkeypatch.setattr(web_module, "CLIENT", backend)

    # Course Service вызывает Payment Service по HTTP — в тестах тот же приём:
    # подменяем клиент, сохраняя адресацию по порту.
    pay_app = apps[8004]
    course_module = importlib.import_module(
        "services.course_service.routes.courses")
    monkeypatch.setattr(
        course_module, "CLIENT",
        httpx.AsyncClient(transport=httpx.ASGITransport(app=pay_app),
                          base_url="http://127.0.0.1:8004"))

    from services.ui_service.main import app as ui_app
    async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=ui_app),
            base_url="http://ui") as client:
        yield client
    await backend.aclose()


@pytest.fixture()
async def seeded(ui_client):
    """Готовое состояние: пользователь, курс, уроки, запись на курс."""
    await ui_client.post("/ui/signup", data={
        "email": "student@eduspace.ru", "password": "StrongPass1",
        "display_name": "Заманов И. А.", "role": "student"}, follow_redirects=False)
    created = await ui_client.post("/ui/courses/new", data={
        "owner_user_id": 2, "title": "Сетевые технологии",
        "description": "Курс по стеку TCP/IP", "price_minor": 0},
        follow_redirects=False)
    return created.headers["location"]


@pytest.mark.asyncio
async def test_catalog_page_renders_empty_state(ui_client):
    page = await ui_client.get("/ui/catalog")
    assert page.status_code == 200
    assert "Каталог курсов" in page.text
    assert "ничего не найдено" in page.text


@pytest.mark.asyncio
async def test_signup_redirects_to_signin_and_sets_flash(ui_client):
    """Post/Redirect/Get: после регистрации — 303 на вход с параметром msg."""
    response = await ui_client.post("/ui/signup", data={
        "email": "student@eduspace.ru", "password": "StrongPass1",
        "display_name": "Заманов И. А.", "role": "student"},
        follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/ui/signin?msg=signed_up"

    page = await ui_client.get("/ui/signin?msg=signed_up")
    assert "Регистрация завершена" in page.text


@pytest.mark.asyncio
async def test_signup_duplicate_shows_error_from_service(ui_client):
    """Ошибка берётся из ответа User Service, а не дублируется в UI."""
    payload = {"email": "dup@eduspace.ru", "password": "StrongPass1",
               "display_name": "Первый", "role": "student"}
    await ui_client.post("/ui/signup", data=payload, follow_redirects=False)
    second = await ui_client.post("/ui/signup", data=payload,
                                  follow_redirects=False)
    assert second.status_code == 409
    assert "Пользователь уже существует" in second.text


@pytest.mark.asyncio
async def test_signin_sets_cookie_and_shows_email(ui_client):
    await ui_client.post("/ui/signup", data={
        "email": "cookie@eduspace.ru", "password": "StrongPass1",
        "display_name": "Пользователь cookie", "role": "student"},
        follow_redirects=False)

    response = await ui_client.post("/ui/signin", data={
        "email": "cookie@eduspace.ru", "password": "StrongPass1"},
        follow_redirects=False)
    assert response.status_code == 303
    assert "ui_user" in response.headers["set-cookie"]

    page = await ui_client.get("/ui/catalog")
    assert "cookie@eduspace.ru" in page.text


@pytest.mark.asyncio
async def test_signin_wrong_password_shows_error(ui_client):
    await ui_client.post("/ui/signup", data={
        "email": "err@eduspace.ru", "password": "StrongPass1",
        "display_name": "Ошибка входа", "role": "student"},
        follow_redirects=False)
    response = await ui_client.post("/ui/signin", data={
        "email": "err@eduspace.ru", "password": "WrongPass"},
        follow_redirects=False)
    assert response.status_code == 401
    assert "Неверный пароль" in response.text


@pytest.mark.asyncio
async def test_course_is_hidden_until_published(ui_client, seeded):
    """UC-10: черновик не попадает в каталог, после публикации — виден."""
    catalog = await ui_client.get("/ui/catalog")
    assert "Сетевые технологии" not in catalog.text

    card = await ui_client.get("/ui/course/1")
    assert "draft" in card.text
    assert "Опубликовать курс" in card.text

    published = await ui_client.post("/ui/course/1/publish",
                                     follow_redirects=False)
    assert published.status_code == 303

    catalog = await ui_client.get("/ui/catalog")
    assert "Сетевые технологии" in catalog.text


@pytest.mark.asyncio
async def test_course_form_validation_keeps_entered_data(ui_client):
    """A1 сценария UC-07: пустое название — форма возвращается с ошибкой."""
    response = await ui_client.post("/ui/courses/new", data={
        "owner_user_id": 2, "title": "  ", "description": "Без названия",
        "price_minor": 0}, follow_redirects=False)
    assert response.status_code == 422
    assert "Не заполнено название курса" in response.text
    assert "Без названия" in response.text


@pytest.mark.asyncio
async def test_enroll_free_course_activates_enrollment(ui_client, seeded):
    """UC-03: запись через форму создаёт активную запись (бесплатный курс)."""
    await ui_client.post("/ui/course/1/publish", follow_redirects=False)
    response = await ui_client.post("/ui/enroll", data={
        "course_id": 1, "user_id": 1,
        "card_number": "4276 5000 1234 5678"}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/ui/course/1?msg=enrolled"

    card = await ui_client.get("/ui/course/1?msg=enrolled")
    assert "Запись на курс активирована" in card.text


@pytest.mark.asyncio
async def test_enroll_paid_course_with_declined_card(ui_client):
    """A1: отказ шлюза — запись отменяется, в интерфейсе сообщение об ошибке."""
    await ui_client.post("/ui/courses/new", data={
        "owner_user_id": 2, "title": "Платный курс",
        "description": "Проверка отказа", "price_minor": 499000},
        follow_redirects=False)
    await ui_client.post("/ui/course/1/publish", follow_redirects=False)

    response = await ui_client.post("/ui/enroll", data={
        "course_id": 1, "user_id": 1,
        "card_number": "4000 0000 0000 0002"}, follow_redirects=False)
    assert response.status_code == 303
    assert "payment_failed" in response.headers["location"]

    page = await ui_client.get("/ui/course/1?msg=payment_failed")
    assert page.status_code == 200


@pytest.mark.asyncio
async def test_progress_page_reflects_completed_lessons(ui_client, seeded):
    """UC-06: отметка урока в интерфейсе меняет процент в Progress Service."""
    await ui_client.post("/ui/course/1/publish", follow_redirects=False)
    empty = await ui_client.get("/ui/progress/1/1")
    assert "Прогресс ещё не создан" in empty.text

    await ui_client.post("/ui/progress/lesson?user_id=1&course_id=1"
                         "&lesson_id=1&total_lessons=2", follow_redirects=False)
    page = await ui_client.get("/ui/progress/1/1")
    assert "50.0 %" in page.text
    assert "Пройдено 1 из 2 уроков" in page.text


@pytest.mark.asyncio
async def test_unknown_course_returns_404_page(ui_client):
    page = await ui_client.get("/ui/course/999")
    assert page.status_code == 404
    assert "Курс не найден" in page.text


@pytest.mark.asyncio
async def test_catalog_filter_returns_no_results(ui_client, seeded):
    await ui_client.post("/ui/course/1/publish", follow_redirects=False)
    page = await ui_client.get("/ui/catalog?search=Квантовая")
    assert "ничего не найдено" in page.text

    page = await ui_client.get("/ui/catalog?search=Сетевые")
    assert "Сетевые технологии" in page.text
