"""Подключение к базе данных User Service.

В ЛР №1 для этого сервиса заявлен PostgreSQL; в лабораторной работе используется
SQLite — строка подключения меняется одной константой, схема и код остаются те же.
"""
import os

from sqlmodel import SQLModel, Session, create_engine
from services.user_service.models.users import User

database_file = os.path.join(os.getenv("DATABASE_DIR", "."),
                             "eduspace_users.db")
database_connection_string = f"sqlite:///{database_file}"
connect_args = {"check_same_thread": False}
engine_url = create_engine(database_connection_string, echo=True,
                           connect_args=connect_args)


def conn():
    """Создаёт таблицы, если их ещё нет (аналог conn() из ПЗ №7)."""
    SQLModel.metadata.create_all(engine_url)


def get_session():
    with Session(engine_url) as session:
        yield session
