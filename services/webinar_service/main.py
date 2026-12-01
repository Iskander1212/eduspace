"""Точка входа Webinar Service (порт 8003)."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from services.webinar_service.database.connection import conn
from services.webinar_service.routes.webinars import webinar_router
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()
    yield


app = FastAPI(title="EduSpace · Webinar Service", lifespan=lifespan)
app.include_router(webinar_router, prefix="/webinar")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    uvicorn.run("services.webinar_service.main:app", host="0.0.0.0", port=8003, reload=True)
