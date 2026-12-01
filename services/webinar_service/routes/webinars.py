"""Маршруты Webinar Service: расписание, создание, регистрация, участие, проведение."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select, Session

from services.webinar_service.database.connection import get_session
from services.webinar_service.models.webinars import (
    Webinar, WebinarCreate, WebinarUpdate, RegistrationRequest,
)

webinar_router = APIRouter(tags=["Webinars"])


def _free_slots(webinar: Webinar) -> int:
    return webinar.capacity - len(webinar.attendees)


@webinar_router.post("/new", status_code=status.HTTP_201_CREATED)
async def create_webinar(new_webinar: WebinarCreate,
                         session: Session = Depends(get_session)) -> dict:
    if not new_webinar.title.strip():
        raise HTTPException(status_code=422, detail="Не заполнено название вебинара.")
    if not new_webinar.starts_at:
        raise HTTPException(status_code=422, detail="Не указана дата проведения.")
    webinar = Webinar(**new_webinar.model_dump())
    session.add(webinar)
    session.commit()
    session.refresh(webinar)
    return {"message": "Вебинар создан.", "webinar_id": webinar.webinar_id}


@webinar_router.get("/", response_model=List[Webinar])
async def schedule(session: Session = Depends(get_session)) -> List[Webinar]:
    """Просмотр расписания."""
    return session.exec(select(Webinar).order_by(Webinar.starts_at)).all()


@webinar_router.get("/{webinar_id}", response_model=Webinar)
async def retrieve_webinar(webinar_id: int,
                           session: Session = Depends(get_session)) -> Webinar:
    webinar = session.get(Webinar, webinar_id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден.")
    return webinar


@webinar_router.put("/edit/{webinar_id}", response_model=Webinar)
async def update_webinar(webinar_id: int, new_data: WebinarUpdate,
                         session: Session = Depends(get_session)) -> Webinar:
    webinar = session.get(Webinar, webinar_id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден.")
    for key, value in new_data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(webinar, key, value)
    session.add(webinar)
    session.commit()
    session.refresh(webinar)
    return webinar


@webinar_router.post("/{webinar_id}/register")
async def register_on_webinar(webinar_id: int, request: RegistrationRequest,
                              session: Session = Depends(get_session)) -> dict:
    """Регистрация на вебинар.

    Повторная регистрация не создаёт вторую запись (аналог атомарного обновления
    MongoDB в ЛР №1). A1: мест нет — 409.
    """
    webinar = session.get(Webinar, webinar_id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден.")
    if any(a.get("user_id") == request.user_id for a in webinar.attendees):
        return {"message": "Вы уже зарегистрированы на этот вебинар.",
                "registration": "duplicate"}
    if _free_slots(webinar) <= 0:
        raise HTTPException(status_code=409, detail="Свободных мест нет.")

    webinar.attendees = webinar.attendees + [
        {"user_id": request.user_id, "registered_at": "2026-11-11T10:00:00",
         "status": "registered"}
    ]
    session.add(webinar)
    session.commit()
    return {"message": "Регистрация подтверждена.",
            "free_slots": _free_slots(webinar)}


@webinar_router.post("/{webinar_id}/start")
async def start_broadcast(webinar_id: int,
                          session: Session = Depends(get_session)) -> dict:
    """Запуск трансляции (UC-08): статус planned → live, ссылка от Сервиса видеоконференций."""
    webinar = session.get(Webinar, webinar_id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден.")
    if webinar.status != "planned":
        raise HTTPException(status_code=409,
                            detail="Трансляцию можно запустить только для запланированного вебинара.")
    webinar.status = "live"
    webinar.meeting_url = f"https://meet.eduspace.ru/w/{webinar.webinar_id}"
    session.add(webinar)
    session.commit()
    return {"message": "Трансляция запущена.", "meeting_url": webinar.meeting_url}


@webinar_router.post("/{webinar_id}/join")
async def join_webinar(webinar_id: int, request: RegistrationRequest,
                       session: Session = Depends(get_session)) -> dict:
    """UC-05: участие включает регистрацию (include). A1: подключение недоступно."""
    webinar = session.get(Webinar, webinar_id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден.")
    if webinar.status != "live":
        raise HTTPException(status_code=409, detail="Трансляция ещё не начата.")
    if not any(a.get("user_id") == request.user_id for a in webinar.attendees):
        raise HTTPException(status_code=403,
                            detail="Сначала зарегистрируйтесь на вебинар.")
    return {"message": "Подключение к вебинару разрешено.",
            "meeting_url": webinar.meeting_url}


@webinar_router.post("/{webinar_id}/finish")
async def finish_webinar(webinar_id: int,
                         session: Session = Depends(get_session)) -> dict:
    webinar = session.get(Webinar, webinar_id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден.")
    webinar.status = "finished"
    session.add(webinar)
    session.commit()
    return {"message": "Вебинар завершён."}
