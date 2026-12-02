"""Payment Service на MongoDB — платежи и возвраты (UC-04).

Документ payment хранит результаты операций и ключ идемпотентности.
Возвраты хранятся вложенным списком в том же документе платежа: отдельная
коллекция refunds в документной модели не нужна.
"""
from datetime import datetime, timezone
from typing import List, Optional

from beanie import Document
from pydantic import BaseModel, Field


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class RefundItem(BaseModel):
    refund_id: str
    amount_minor: int
    status: str = "succeeded"
    reason: str = ""
    created_at: str = Field(default_factory=utc_now)


class Payment(Document):
    user_id: str
    order_id: str
    provider_payment_id: str = ""
    amount_minor: int
    currency: str = "RUB"
    status: str = "pending"                 # pending | succeeded | failed
    idempotency_key: str
    refunds: List[RefundItem] = []
    created_at: str = Field(default_factory=utc_now)

    class Settings:
        name = "payments"


class PaymentCreate(BaseModel):
    user_id: str
    order_id: str
    amount_minor: int
    currency: str = "RUB"
    card_number: str = "4276 5000 1234 5678"   # тестовая карта: успех
    idempotency_key: Optional[str] = None


class RefundCreate(BaseModel):
    reason: str = ""
