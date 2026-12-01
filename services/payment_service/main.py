"""Точка входа Payment Service (порт 8004)."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from services.payment_service.database.connection import conn
from services.payment_service.routes.payments import payment_router
import uvicorn


@asynccontextmanager
async def lifespan(app: FastAPI):
    conn()
    yield


app = FastAPI(title="EduSpace · Payment Service", lifespan=lifespan)
app.include_router(payment_router, prefix="/payment")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    uvicorn.run("services.payment_service.main:app", host="0.0.0.0", port=8004, reload=True)
