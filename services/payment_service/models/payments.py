"""Payment Service — платежи и возвраты (UC-04).

Таблицы payments и refunds. Идемпотентность обеспечивается полем
idempotency_key с ограничением UNIQUE — повторный запрос не создаёт второй платёж.
"""
from typing import Optional
from sqlmodel import SQLModel, Field


class Payment(SQLModel, table=True):
    __tablename__ = "payments"

    payment_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    order_id: str = Field(index=True)
    provider_payment_id: str = ""
    amount_minor: int
    currency: str = "RUB"
    status: str = "pending"                 # pending | succeeded | failed | refunded
    idempotency_key: str = Field(unique=True, index=True)


class Refund(SQLModel, table=True):
    __tablename__ = "refunds"

    refund_id: Optional[int] = Field(default=None, primary_key=True)
    payment_id: int = Field(index=True)
    amount_minor: int
    status: str = "pending"                 # pending | succeeded | failed
    reason: str = ""


class PaymentCreate(SQLModel):
    user_id: int
    order_id: str
    amount_minor: int
    currency: str = "RUB"
    card_number: str = "4276 5000 1234 5678"   # тестовая карта: успех


class RefundCreate(SQLModel):
    payment_id: int
    reason: str = ""
