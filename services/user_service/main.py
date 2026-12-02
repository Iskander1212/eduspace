"""Точка входа User Service (MongoDB, порт 8001).

Документы хранятся в базе eduspace_users; страница /db-view показывает
содержимое коллекции в табличном виде — так проверяется сохранение документов.
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse

from services.user_service.database.connection import DATABASE_URL, init_db
from services.user_service.models.users import User
from services.user_service.routes.users import user_router

HEAD = (
    "<th>_id (ObjectId)</th><th>email</th><th>display_name</th><th>roles</th><th>status</th><th>created_at</th>"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация Beanie при старте приложения (аналог conn() из ПЗ №7)."""
    await init_db()
    yield


app = FastAPI(title="EduSpace — User Service (MongoDB)", version="2.0.0", lifespan=lifespan)
app.include_router(user_router, prefix="/users")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


@app.get("/db-view", response_class=HTMLResponse)
async def db_view():
    """Табличный просмотр коллекции users базы eduspace_users."""
    docs = await User.find_all().to_list()
    rows = "".join(
        f"<tr><td>{u.id}</td><td>{u.email}</td><td>{u.display_name}</td>"
        f"<td>{','.join(u.roles)}</td><td>{u.status}</td><td>{u.created_at}</td></tr>"
        for u in docs
    )
    return (
        "<html><head><meta charset='utf-8'></head>"
        "<body style='font-family:sans-serif;padding:20px'>"
        f"<h2>MongoDB: {DATABASE_URL} — коллекция users ({len(docs)} док.)</h2>"
        "<table border='1' cellpadding='6' cellspacing='0' "
        f"style='border-collapse:collapse;font-size:13px'>{HEAD}{rows}</table>"
        "</body></html>"
    )


if __name__ == "__main__":
    uvicorn.run("services.user_service.main:app", host="127.0.0.1", port=8001, reload=True)
