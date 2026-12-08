"""Общие фикстуры автотестов EduSpace.

Каждый тест получает собственные сервисы с временными файлами SQLite: движок
создаётся заново во временном каталоге (tmp_path), поэтому тесты не зависят от
порядка запуска и не изменяют рабочие базы. HTTP-запросы передаются приложению
напрямую транспортом httpx.ASGITransport — реальный сокет не открывается.
"""
import importlib
import os
import sys

import httpx
import pytest
from sqlmodel import SQLModel, create_engine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _service(module_path, db_file):
    """Пересоздаёт движок сервиса на пустой файл и возвращает приложение."""
    module = importlib.import_module(module_path)
    engine = create_engine(f"sqlite:///{db_file}",
                           connect_args={"check_same_thread": False})
    SQLModel.metadata.create_all(engine)
    module.engine_url = engine          # get_session читает движок из модуля
    return module


@pytest.fixture()
def client_factory(tmp_path, monkeypatch):
    """Фабрика клиентов: даёт приложение нужного сервиса на чистой БД."""
    monkeypatch.chdir(tmp_path)
    counter = {"n": 0}

    def factory(service):
        counter["n"] += 1
        module = _service(f"services.{service}_service.database.connection",
                          f"{service}_{counter['n']}.db")
        app = importlib.import_module(f"services.{service}_service.main").app
        app._test_connection = module        # доступ к движку из теста
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://service")

    return factory
