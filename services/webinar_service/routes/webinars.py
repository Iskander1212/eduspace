"""Маршруты Webinar Service (MongoDB): создание, регистрация, участие."""
from typing import List

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException

from services.webinar_service.database.connection import Database
from services.webinar_service.models.webinars import (
    JoinRequest, Webinar, WebinarUpdate,
)

webinar_router = APIRouter(tags=["Webinar Service (MongoDB)"])
webinar_database = Database(Webinar)


@webinar_router.post("/new", status_code=201)
async def create_webinar(webinar: Webinar) -> dict:
    await webinar_database.save(webinar)
    return {"message": "Вебинар создан и сохранён в MongoDB!",
            "webinar_id": str(webinar.id)}


@webinar_router.get("/", response_model=List[Webinar])
async def list_webinars() -> List[Webinar]:
    return await webinar_database.get_all()


@webinar_router.get("/{id}", response_model=Webinar)
async def get_webinar(id: PydanticObjectId) -> Webinar:
    webinar = await webinar_database.get(id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден в MongoDB.")
    return webinar


@webinar_router.put("/edit/{id}", response_model=Webinar)
async def update_webinar(id: PydanticObjectId, body: WebinarUpdate) -> Webinar:
    updated = await webinar_database.update(id, body)
    if not updated:
        raise HTTPException(status_code=404, detail="Вебинар не найден в MongoDB.")
    return updated


@webinar_router.post("/{id}/register")
async def register_attendee(id: PydanticObjectId, req: JoinRequest) -> dict:
    """Регистрация на вебинар: повторная регистрация и отсутствие мест (UC-05 A1)."""
    webinar = await webinar_database.get(id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден в MongoDB.")
    if req.user_id in webinar.attendees:
        return {"message": "Вы уже зарегистрированы на этот вебинар.",
                "registration": "duplicate"}
    if len(webinar.attendees) >= webinar.capacity:
        raise HTTPException(status_code=409, detail="Свободных мест нет.")
    webinar.attendees.append(req.user_id)
    await webinar.save()
    return {"message": "Регистрация подтверждена.",
            "free_slots": webinar.capacity - len(webinar.attendees)}


@webinar_router.post("/{id}/join")
async def join_webinar(id: PydanticObjectId, req: JoinRequest) -> dict:
    """Вход в трансляцию: A1 — без регистрации вход запрещён (403)."""
    webinar = await webinar_database.get(id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден в MongoDB.")
    if req.user_id not in webinar.attendees:
        raise HTTPException(status_code=403,
                            detail="Сначала зарегистрируйтесь на вебинар.")
    if webinar.status != "live":
        raise HTTPException(status_code=409, detail="Трансляция ещё не началась.")
    return {"message": "Подключение к вебинару разрешено.",
            "meeting_url": webinar.meeting_url}


@webinar_router.post("/{id}/start", response_model=Webinar)
async def start_webinar(id: PydanticObjectId) -> Webinar:
    webinar = await webinar_database.get(id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден в MongoDB.")
    webinar.status = "live"
    if not webinar.meeting_url:
        webinar.meeting_url = f"https://meet.eduspace.ru/w/{id}"
    await webinar.save()
    return webinar


@webinar_router.post("/{id}/finish", response_model=Webinar)
async def finish_webinar(id: PydanticObjectId) -> Webinar:
    webinar = await webinar_database.get(id)
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебинар не найден в MongoDB.")
    webinar.status = "finished"
    await webinar.save()
    return webinar


@webinar_router.delete("/delete/{id}")
async def delete_webinar(id: PydanticObjectId) -> dict:
    if not await webinar_database.delete(id):
        raise HTTPException(status_code=404, detail="Вебинар не найден в MongoDB.")
    return {"message": "Вебинар удалён из MongoDB."}
