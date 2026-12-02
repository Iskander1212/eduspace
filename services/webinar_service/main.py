"""Точка входа Webinar Service (MongoDB, порт 8003).

Документы хранятся в базе eduspace_webinars; страница /db-view показывает
содержимое коллекции в табличном виде — так проверяется сохранение документов.
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse

from services.webinar_service.database.connection import DATABASE_URL, init_db
from services.webinar_service.models.webinars import Webinar
from services.webinar_service.routes.webinars import webinar_router

HEAD = (
    "<th>_id (ObjectId)</th><th>course_id</th><th>title</th><th>starts_at</th><th>status</th><th>capacity</th><th>участников</th>"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация Beanie при старте приложения (аналог conn() из ПЗ №7)."""
    await init_db()
    yield


app = FastAPI(title="EduSpace — Webinar Service (MongoDB)", version="2.0.0", lifespan=lifespan)
app.include_router(webinar_router, prefix="/webinars")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


@app.get("/db-view", response_class=HTMLResponse)
async def db_view():
    """Табличный просмотр коллекции webinars базы eduspace_webinars."""
    docs = await Webinar.find_all().to_list()
    rows = "".join(
        f"<tr><td>{w.id}</td><td>{w.course_id}</td><td>{w.title}</td>"
        f"<td>{w.starts_at}</td><td>{w.status}</td><td>{w.capacity}</td>"
        f"<td>{len(w.attendees)}</td></tr>"
        for w in docs
    )
    return (
        "<html><head><meta charset='utf-8'></head>"
        "<body style='font-family:sans-serif;padding:20px'>"
        f"<h2>MongoDB: {DATABASE_URL} — коллекция webinars ({len(docs)} док.)</h2>"
        "<table border='1' cellpadding='6' cellspacing='0' "
        f"style='border-collapse:collapse;font-size:13px'>{HEAD}{rows}</table>"
        "</body></html>"
    )


if __name__ == "__main__":
    uvicorn.run("services.webinar_service.main:app", host="127.0.0.1", port=8003, reload=True)
