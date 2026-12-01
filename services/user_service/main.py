"""Точка входа User Service (порт 8001)."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from services.user_service.database.connection import conn
from services.user_service.routes.users import user_router
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Создание таблиц при старте (современная замена on_event("startup"))."""
    conn()
    yield


app = FastAPI(title="EduSpace · User Service", lifespan=lifespan)
app.include_router(user_router, prefix="/user")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    uvicorn.run("services.user_service.main:app", host="0.0.0.0", port=8001, reload=True)
