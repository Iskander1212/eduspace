from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

class Payment(SQLModel, table=True):
    __tablename__ = "payments"
    payment_id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    order_id: str = Field(index=True, max_length=64)
    provider_payment_id: Optional[str] = Field(default=None, max_length=128)
    amount_minor: int = Field(ge=0)
    currency: str = Field(default="RUB", max_length=3)
    status: str = Field(default="pending", max_length=32)
    idempotency_key: str = Field(unique=True, index=True, max_length=128)
    created_at: str = Field(default_factory=utc_now_iso)

class Refund(SQLModel, table=True):
    __tablename__ = "refunds"
    refund_id: Optional[int] = Field(default=None, primary_key=True)
    payment_id: int = Field(foreign_key="payments.payment_id", index=True)
    amount_minor: int = Field(ge=0)
    status: str = Field(default="pending", max_length=32)
    reason: Optional[str] = Field(default=None, max_length=255)
    created_at: str = Field(default_factory=utc_now_iso)
