"""Точка входа Progress Service (порт 8005)."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from services.progress_service.database.connection import conn
from services.progress_service.routes.progress import progress_router
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()
    yield


app = FastAPI(title="EduSpace · Progress Service", lifespan=lifespan)
app.include_router(progress_router, prefix="/progress")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    uvicorn.run("services.progress_service.main:app", host="0.0.0.0", port=8005, reload=True)
