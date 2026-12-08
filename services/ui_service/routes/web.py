"""Маршруты веб-интерфейса EduSpace (Jinja2).

UI не работает с базой напрямую: каждый обработчик формы — это клиент REST API
микросервисов. Такой вариант выбран осознанно: интерфейс и API используют один
и тот же контракт, и любое изменение схемы сразу видно в обоих местах.

Схема Post/Redirect/Get: после успешного POST отдаётся RedirectResponse 303 на
страницу со списком и параметром msg, по которому шаблон выводит уведомление.
"""
import os
from pathlib import Path
from typing import Optional

import httpx
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from services.ui_service.models import (
    SignUpForm, SignInForm, CourseForm, EnrollForm,
)


TEMPLATES_DIR = str(Path(__file__).resolve().parent.parent / "templates")

web_router = APIRouter(tags=["UI (Jinja2)"])
templates = Jinja2Templates(directory=TEMPLATES_DIR)

USER_URL = os.getenv("USER_URL", "http://127.0.0.1:8001")
COURSE_URL = os.getenv("COURSE_URL", "http://127.0.0.1:8002")
WEBINAR_URL = os.getenv("WEBINAR_URL", "http://127.0.0.1:8003")
PAYMENT_URL = os.getenv("PAYMENT_URL", "http://127.0.0.1:8004")
PROGRESS_URL = os.getenv("PROGRESS_URL", "http://127.0.0.1:8005")

FLASH_MESSAGES = {
    "signed_up": ("success", "Регистрация завершена. Теперь можно войти."),
    "signed_in": ("success", "Вход выполнен успешно."),
    "signed_out": ("info", "Вы вышли из системы."),
    "course_created": ("success", "Курс создан и отправлен на модерацию."),
    "published": ("success", "Курс опубликован и добавлен в каталог."),
    "enrolled": ("success", "Запись на курс активирована."),
    "cancelled": ("warning", "Запись на курс отменена."),
    "lesson_done": ("success", "Урок отмечен как завершённый."),
    "payment_failed": ("error", "Оплата не прошла: шлюз отклонил карту, "
                                "запись не активирована."),
}

CLIENT = httpx.AsyncClient(timeout=6.0)


def flash_context(request: Request, msg: Optional[str] = None) -> dict:
    kind, text = FLASH_MESSAGES.get(msg, ("", ""))
    return {"request": request, "flash_kind": kind, "flash_text": text}


@web_router.get("/", response_class=HTMLResponse)
async def ui_home(request: Request):
    """Главная страница: каталог опубликованных курсов (UC-01)."""
    response = await CLIENT.get(f"{COURSE_URL}/course/")
    courses = response.json() if response.status_code == 200 else []
    context = flash_context(request)
    context.update({
        "courses": courses,
        "page": "catalog",
        "total": len(courses),
        "user": current_user(request),
    })
    return templates.TemplateResponse(request, "catalog.html", context)


@web_router.get("/ui/catalog", response_class=HTMLResponse)
async def ui_catalog(request: Request, msg: str = "",
                     search: str = "", max_price: int = -1):
    """Каталог с фильтрами: поиск по названию и верхняя граница цены."""
    params = {"search": search, "max_price": max_price}
    response = await CLIENT.get(f"{COURSE_URL}/course/", params=params)
    courses = response.json() if response.status_code == 200 else []
    context = flash_context(request, msg)
    context.update({
        "courses": courses,
        "page": "catalog",
        "total": len(courses),
        "search": search,
        "max_price": max_price,
        "empty": len(courses) == 0,
        "user": current_user(request),
    })
    return templates.TemplateResponse(request, "catalog.html", context)


@web_router.get("/ui/signup", response_class=HTMLResponse)
async def ui_signup_page(request: Request, msg: str = ""):
    context = flash_context(request, msg)
    context.update({"page": "signup", "mode": "signup"})
    return templates.TemplateResponse(request, "auth.html", context)


@web_router.post("/ui/signup", response_class=HTMLResponse)
async def ui_signup_submit(request: Request,
                           form: SignUpForm = Depends(SignUpForm.as_form)):
    """Регистрация через браузер. A1: e-mail занят или пароль короткий (409/422)."""
    if "@" not in form.email:
        context = flash_context(request)
        context.update({"page": "signup", "mode": "signup",
                        "error": "Введите корректный адрес электронной почты.",
                        "email": form.email, "display_name": form.display_name})
        return templates.TemplateResponse(request, "auth.html", context,
                                          status_code=422)

    response = await CLIENT.post(f"{USER_URL}/user/signup", json=form.model_dump())
    if response.status_code >= 400:
        detail = response.json().get("detail", "Не удалось зарегистрироваться.")
        context = flash_context(request)
        context.update({"page": "signup", "mode": "signup", "error": detail,
                        "email": form.email, "display_name": form.display_name})
        return templates.TemplateResponse(request, "auth.html", context,
                                          status_code=response.status_code)

    return RedirectResponse(url="/ui/signin?msg=signed_up",
                            status_code=status.HTTP_303_SEE_OTHER)


@web_router.get("/ui/signin", response_class=HTMLResponse)
async def ui_signin_page(request: Request, msg: str = ""):
    context = flash_context(request, msg)
    context.update({"page": "signin", "mode": "signin"})
    return templates.TemplateResponse(request, "auth.html", context)


@web_router.post("/ui/signin", response_class=HTMLResponse)
async def ui_signin_submit(request: Request,
                           form: SignInForm = Depends(SignInForm.as_form)):
    """Вход через браузер. Успех запоминается в cookie ui_user."""
    response = await CLIENT.post(f"{USER_URL}/user/signin", json=form.model_dump())
    if response.status_code >= 400:
        detail = response.json().get("detail", "Неверные учётные данные.")
        context = flash_context(request)
        context.update({"page": "signin", "mode": "signin", "error": detail,
                        "email": form.email})
        return templates.TemplateResponse(request, "auth.html", context,
                                          status_code=response.status_code)

    data = response.json()
    redirect = RedirectResponse(url=f"/ui/catalog?msg=signed_in",
                                status_code=status.HTTP_303_SEE_OTHER)
    redirect.set_cookie("ui_user", f"{data['user_id']}:{form.email}",
                        httponly=True, samesite="lax")
    redirect.set_cookie("ui_roles", ",".join(data.get("roles", [])),
                        httponly=True, samesite="lax")
    return redirect


@web_router.get("/ui/logout")
async def ui_logout():
    redirect = RedirectResponse(url="/ui/catalog?msg=signed_out",
                                status_code=status.HTTP_303_SEE_OTHER)
    redirect.delete_cookie("ui_user")
    redirect.delete_cookie("ui_roles")
    return redirect


def current_user(request: Request) -> Optional[dict]:
    raw = request.cookies.get("ui_user", "")
    if ":" not in raw:
        return None
    user_id, _, email = raw.partition(":")
    return {"user_id": int(user_id), "email": email,
            "roles": request.cookies.get("ui_roles", "").split(",")}


@web_router.get("/ui/course/{course_id}", response_class=HTMLResponse)
async def ui_course(request: Request, course_id: int, msg: str = ""):
    """Карточка курса: описание, уроки, форма записи и управления автором."""
    course = await CLIENT.get(f"{COURSE_URL}/course/{course_id}")
    if course.status_code != 200:
        context = flash_context(request)
        context.update({"page": "catalog", "code": 404,
                        "title": "Курс не найден",
                        "hint": "Вернитесь в каталог и выберите другой курс."})
        return templates.TemplateResponse(request, "error.html", context,
                                          status_code=404)

    lessons = await CLIENT.get(f"{COURSE_URL}/course/{course_id}/lessons")
    context = flash_context(request, msg)
    context.update({
        "page": "course",
        "course": course.json(),
        "lessons": lessons.json() if lessons.status_code == 200 else [],
        "user": current_user(request),
        "msg": msg,
    })
    return templates.TemplateResponse(request, "course.html", context)


@web_router.post("/ui/course/{course_id}/publish", response_class=HTMLResponse)
async def ui_publish(course_id: int):
    """Модерация (UC-10): публикация курса из интерфейса."""
    await CLIENT.put(f"{COURSE_URL}/course/publish/{course_id}")
    return RedirectResponse(url=f"/ui/course/{course_id}?msg=published",
                            status_code=status.HTTP_303_SEE_OTHER)


@web_router.get("/ui/courses/new", response_class=HTMLResponse)
async def ui_course_new_page(request: Request):
    context = flash_context(request)
    context.update({"page": "new_course", "user": current_user(request)})
    return templates.TemplateResponse(request, "course_new.html", context)


@web_router.post("/ui/courses/new", response_class=HTMLResponse)
async def ui_course_new_submit(request: Request,
                               form: CourseForm = Depends(CourseForm.as_form)):
    """Создание курса (UC-07). A1: пустое название — 422 без создания записи."""
    if not form.title.strip():
        context = flash_context(request)
        context.update({"page": "new_course", "user": current_user(request),
                        "error": "Не заполнено название курса.", "form": form})
        return templates.TemplateResponse(request, "course_new.html", context,
                                          status_code=422)

    response = await CLIENT.post(f"{COURSE_URL}/course/new", json=form.model_dump())
    if response.status_code >= 400:
        context = flash_context(request)
        context.update({"page": "new_course", "user": current_user(request),
                        "error": response.json().get("detail", "Ошибка создания."),
                        "form": form})
        return templates.TemplateResponse(request, "course_new.html", context,
                                          status_code=response.status_code)

    course_id = response.json()["course_id"]
    return RedirectResponse(url=f"/ui/course/{course_id}?msg=course_created",
                            status_code=status.HTTP_303_SEE_OTHER)


@web_router.post("/ui/enroll", response_class=HTMLResponse)
async def ui_enroll(request: Request,
                    form: EnrollForm = Depends(EnrollForm.as_form)):
    """Запись на курс (UC-03) вместе с оплатой (UC-04) — include.

    Платёж инициирует Course Service: интерфейс передаёт номер карты в теле
    запроса, но сам с Payment Service не взаимодействует. Так сохраняется
    единственный владелец операции — Course Service.
    """
    response = await CLIENT.post(f"{COURSE_URL}/course/enroll",
                                 json=form.model_dump())
    if response.status_code == 402:
        return RedirectResponse(
            url=f"/ui/course/{form.course_id}?msg=payment_failed",
            status_code=status.HTTP_303_SEE_OTHER)
    if response.status_code >= 400:
        return RedirectResponse(
            url=f"/ui/course/{form.course_id}?msg=payment_failed",
            status_code=status.HTTP_303_SEE_OTHER)

    return RedirectResponse(url=f"/ui/course/{form.course_id}?msg=enrolled",
                            status_code=status.HTTP_303_SEE_OTHER)


@web_router.get("/ui/progress/{user_id}/{course_id}", response_class=HTMLResponse)
async def ui_progress(request: Request, user_id: int, course_id: int,
                      msg: str = ""):
    """Экран прогресса: сводка из Progress Service и список уроков (UC-06)."""
    progress = await CLIENT.get(f"{PROGRESS_URL}/progress/{user_id}/{course_id}")
    lessons = await CLIENT.get(f"{COURSE_URL}/course/{course_id}/lessons")
    context = flash_context(request, msg)
    context.update({
        "page": "progress",
        "progress": progress.json() if progress.status_code == 200 else None,
        "lessons": lessons.json() if lessons.status_code == 200 else [],
        "user": current_user(request),
        "user_id": user_id,
        "course_id": course_id,
    })
    return templates.TemplateResponse(request, "progress.html", context)


@web_router.post("/ui/progress/lesson", response_class=HTMLResponse)
async def ui_lesson_complete(user_id: int = 0, course_id: int = 0,
                             lesson_id: int = 0, total_lessons: int = 4):
    """Отметка урока завершённым (UC-06) из интерфейса."""
    await CLIENT.post(f"{PROGRESS_URL}/progress/lesson/complete", json={
        "user_id": user_id, "course_id": course_id,
        "lesson_id": lesson_id, "total_lessons": total_lessons,
    })
    return RedirectResponse(
        url=f"/ui/progress/{user_id}/{course_id}?msg=lesson_done",
        status_code=status.HTTP_303_SEE_OTHER)
