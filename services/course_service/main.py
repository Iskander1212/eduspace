"""Точка входа Course Service (порт 8002)."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from services.course_service.database.connection import conn
from services.course_service.routes.courses import course_router
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()
    yield


app = FastAPI(title="EduSpace · Course Service", lifespan=lifespan)
app.include_router(course_router, prefix="/course")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    uvicorn.run("services.course_service.main:app", host="0.0.0.0", port=8002, reload=True)
