"""Точка входа Payment Service (MongoDB, порт 8004).

Документы хранятся в базе eduspace_payments; страница /db-view показывает
содержимое коллекции в табличном виде — так проверяется сохранение документов.
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse

from services.payment_service.database.connection import DATABASE_URL, init_db
from services.payment_service.models.payments import Payment
from services.payment_service.routes.payments import payment_router

HEAD = (
    "<th>_id (ObjectId)</th><th>order_id</th><th>user_id</th><th>amount</th><th>status</th><th>provider_payment_id</th><th>возвратов</th>"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Инициализация Beanie при старте приложения (аналог conn() из ПЗ №7)."""
    await init_db()
    yield


app = FastAPI(title="EduSpace — Payment Service (MongoDB)", version="2.0.0", lifespan=lifespan)
app.include_router(payment_router, prefix="/payments")


@app.get("/")
async def home():
    return RedirectResponse(url="/docs")


@app.get("/db-view", response_class=HTMLResponse)
async def db_view():
    """Табличный просмотр коллекции payments базы eduspace_payments."""
    docs = await Payment.find_all().to_list()
    rows = "".join(
        f"<tr><td>{p.id}</td><td>{p.order_id}</td><td>{p.user_id}</td>"
        f"<td>{p.amount_minor} {p.currency}</td><td>{p.status}</td>"
        f"<td>{p.provider_payment_id}</td><td>{len(p.refunds)}</td></tr>"
        for p in docs
    )
    return (
        "<html><head><meta charset='utf-8'></head>"
        "<body style='font-family:sans-serif;padding:20px'>"
        f"<h2>MongoDB: {DATABASE_URL} — коллекция payments ({len(docs)} док.)</h2>"
        "<table border='1' cellpadding='6' cellspacing='0' "
        f"style='border-collapse:collapse;font-size:13px'>{HEAD}{rows}</table>"
        "</body></html>"
    )


if __name__ == "__main__":
    uvicorn.run("services.payment_service.main:app", host="127.0.0.1", port=8004, reload=True)
