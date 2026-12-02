"""Точка входа Progress Service (MongoDB, порт 8005).

Документы хранятся в базе eduspace_progress; страница /db-view показывает
содержимое коллекции в табличном виде — так проверяется сохранение документов.
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse

from services.progress_service.database.connection import DATABASE_URL, init_db
from services.progress_service.models.progress import CourseProgress
from services.progress_service.routes.progress import progress_router

HEAD = (
    "<th>_id (ObjectId)</th><th>user_id</th><th>course_id</th><th>уроков пройдено</th><th>всего</th><th>percent</th>"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация Beanie при старте приложения (аналог conn() из ПЗ №7)."""
    await init_db()
    yield


app = FastAPI(title="EduSpace — Progress Service (MongoDB)", version="2.0.0", lifespan=lifespan)
app.include_router(progress_router, prefix="/progresss")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


@app.get("/db-view", response_class=HTMLResponse)
async def db_view():
    """Табличный просмотр коллекции progresss базы eduspace_progress."""
    docs = await CourseProgress.find_all().to_list()
    rows = "".join(
        f"<tr><td>{d.id}</td><td>{d.user_id}</td><td>{d.course_id}</td>"
        f"<td>{len(d.completed_lessons)}</td><td>{d.total_lessons}</td><td>{d.percent}</td></tr>"
        for d in docs
    )
    return (
        "<html><head><meta charset='utf-8'></head>"
        "<body style='font-family:sans-serif;padding:20px'>"
        f"<h2>MongoDB: {DATABASE_URL} — коллекция progresss ({len(docs)} док.)</h2>"
        "<table border='1' cellpadding='6' cellspacing='0' "
        f"style='border-collapse:collapse;font-size:13px'>{HEAD}{rows}</table>"
        "</body></html>"
    )


if __name__ == "__main__":
    uvicorn.run("services.progress_service.main:app", host="127.0.0.1", port=8005, reload=True)
