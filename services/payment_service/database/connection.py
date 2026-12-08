"""Подключение к базе данных Payment Service."""
import os

from sqlmodel import SQLModel, Session, create_engine
from services.payment_service.models.payments import Payment, Refund

database_file = os.path.join(os.getenv("DATABASE_DIR", "."),
                             "eduspace_payments.db")
database_connection_string = f"sqlite:///{database_file}"
connect_args = {"check_same_thread": False}
engine_url = create_engine(database_connection_string, echo=True,
                           connect_args=connect_args)


def conn():
    SQLModel.metadata.create_all(engine_url)


def get_session():
    with Session(engine_url) as session:
        yield session
