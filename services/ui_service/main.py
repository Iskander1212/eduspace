"""Точка входа Web UI Service (порт 8006).

Сервис не имеет собственной базы данных: он рендерит страницы Jinja2 и
обращается к REST API остальных сервисов. Ports and adapters: UI — адаптер,
API — ядро.
"""
from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from services.ui_service.routes.web import web_router

app = FastAPI(title="EduSpace · Web UI")
app.include_router(web_router)


@app.get("/docs-ui")
async def docs_hint():
    return RedirectResponse(url="/ui/catalog")
