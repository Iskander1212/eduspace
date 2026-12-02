"""Подключение к MongoDB и универсальный класс Database (по образцу ПЗ №8).

Асинхронный драйвер PyMongo (AsyncMongoClient) + ODM Beanie. Каждый микросервис работает со своей
базой (Database-per-Service), поэтому строка подключения задаётся переменной
окружения DATABASE_URL и по умолчанию указывает на eduspace_progress.
"""
import os
from typing import Any, List

from beanie import PydanticObjectId, init_beanie
from pymongo import AsyncMongoClient
from pydantic import BaseModel

from services.progress_service.models.progress import (
    Assignment, CourseProgress, QuizAttempt,
)

DATABASE_URL = os.getenv("DATABASE_URL", "mongodb://localhost:27017/eduspace_progress")


async def init_db() -> None:
    """Создание асинхронного клиента и инициализация Beanie при старте."""
    client = AsyncMongoClient(DATABASE_URL)
    await init_beanie(
        database=client.get_default_database(),
        document_models=[CourseProgress, Assignment, QuizAttempt],
    )


class Database:
    """Обёртка над Beanie: единый набор CRUD-операций для всех сервисов."""

    def __init__(self, model):
        self.model = model

    async def save(self, document) -> Any:
        return await document.create()

    async def get(self, id: PydanticObjectId) -> Any:
        doc = await self.model.get(id)
        return doc if doc else False

    async def get_all(self) -> List[Any]:
        return await self.model.find_all().to_list()

    async def update(self, id: PydanticObjectId, body: BaseModel) -> Any:
        data = body.model_dump(exclude_none=True)
        doc = await self.get(id)
        if not doc:
            return False
        if data:
            await doc.update({"$set": data})
        return await self.get(id)

    async def delete(self, id: PydanticObjectId) -> bool:
        doc = await self.get(id)
        if not doc:
            return False
        await doc.delete()
        return True
