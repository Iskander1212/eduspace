"""Точка входа Course Service (MongoDB, порт 8002).

Документы хранятся в базе eduspace_courses; страница /db-view показывает
содержимое коллекции в табличном виде — так проверяется сохранение документов.
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse

from services.course_service.database.connection import DATABASE_URL, init_db
from services.course_service.models.courses import Course
from services.course_service.routes.courses import course_router

HEAD = (
    "<th>_id (ObjectId)</th><th>owner_user_id</th><th>title</th><th>price</th><th>status</th><th>уроков</th><th>записано</th><th>created_at</th>"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация Beanie при старте приложения (аналог conn() из ПЗ №7)."""
    await init_db()
    yield


app = FastAPI(title="EduSpace — Course Service (MongoDB)", version="2.0.0", lifespan=lifespan)
app.include_router(course_router, prefix="/courses")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


@app.get("/db-view", response_class=HTMLResponse)
async def db_view():
    """Табличный просмотр коллекции courses базы eduspace_courses."""
    docs = await Course.find_all().to_list()
    rows = "".join(
        f"<tr><td>{c.id}</td><td>{c.owner_user_id}</td><td>{c.title}</td>"
        f"<td>{c.price_minor} {c.currency}</td><td>{c.status}</td>"
        f"<td>{len(c.lessons)}</td><td>{len(c.enrolled_users)}</td><td>{c.created_at}</td></tr>"
        for c in docs
    )
    return (
        "<html><head><meta charset='utf-8'></head>"
        "<body style='font-family:sans-serif;padding:20px'>"
        f"<h2>MongoDB: {DATABASE_URL} — коллекция courses ({len(docs)} док.)</h2>"
        "<table border='1' cellpadding='6' cellspacing='0' "
        f"style='border-collapse:collapse;font-size:13px'>{HEAD}{rows}</table>"
        "</body></html>"
    )


if __name__ == "__main__":
    uvicorn.run("services.course_service.main:app", host="127.0.0.1", port=8002, reload=True)
