"""Маршруты Payment Service: создание платежа, подтверждение, возврат, история.

Внешний Платёжный шлюз эмулируется функцией call_gateway(): в ЛР №1 он показан
на диаграмме как актёр со стереотипом «system». Тестовые карты:
  4276 5000 1234 5678 — успех, 4000 0000 0000 0002 — отказ.
"""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import select, Session

from services.payment_service.database.connection import get_session
from services.payment_service.models.payments import (
    Payment, Refund, PaymentCreate, RefundCreate,
)

payment_router = APIRouter(tags=["Payments"])

DECLINE_CARD = "4000000000000002"


def normalize(card_number: str) -> str:
    return card_number.replace(" ", "")


def call_gateway(amount_minor: int, card_number: str) -> tuple[bool, str]:
    """Эмуляция внешнего платёжного шлюза.

    Возвращает (успех, идентификатор платежа у провайдера).
    """
    if normalize(card_number) == DECLINE_CARD:
        return False, ""
    return True, f"prov_{abs(hash((amount_minor, card_number))) % 10**10}"


@payment_router.post("/create", status_code=status.HTTP_201_CREATED)
async def create_payment(request: PaymentCreate,
                         session: Session = Depends(get_session)) -> dict:
    """UC-04. A1: Платёжный шлюз возвращает отказ — платёж сохраняется как failed."""
    if request.amount_minor <= 0:
        raise HTTPException(status_code=422, detail="Сумма должна быть больше нуля.")

    key = f"{request.user_id}:{request.order_id}"
    existing = session.exec(
        select(Payment).where(Payment.idempotency_key == key)
    ).first()
    if existing:                            # идемпотентность: платёж уже создавался
        return {"message": "Платёж уже создан (идемпотентный повтор).",
                "payment_id": existing.payment_id, "status": existing.status}

    ok, provider_id = call_gateway(request.amount_minor, request.card_number)
    payment = Payment(
        user_id=request.user_id, order_id=request.order_id,
        provider_payment_id=provider_id, amount_minor=request.amount_minor,
        currency=request.currency,
        status="succeeded" if ok else "failed",
        idempotency_key=key,
    )
    session.add(payment)
    session.commit()
    session.refresh(payment)

    if not ok:
        raise HTTPException(status_code=402, detail="Платёж отклонён провайдером.")

    return {"message": "Оплата проведена.", "payment_id": payment.payment_id,
            "status": payment.status}


@payment_router.get("/{payment_id}", response_model=Payment)
async def retrieve_payment(payment_id: int,
                           session: Session = Depends(get_session)) -> Payment:
    payment = session.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Платёж не найден.")
    return payment


@payment_router.get("/history/{user_id}", response_model=List[Payment])
async def payment_history(user_id: int,
                          session: Session = Depends(get_session)) -> List[Payment]:
    return session.exec(select(Payment).where(Payment.user_id == user_id)).all()


@payment_router.post("/refund", status_code=status.HTTP_201_CREATED)
async def create_refund(request: RefundCreate,
                        session: Session = Depends(get_session)) -> dict:
    """Оформление возврата включает возврат у провайдера (include)."""
    payment = session.get(Payment, request.payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Платёж не найден.")
    if payment.status != "succeeded":
        raise HTTPException(status_code=409,
                            detail="Возврат возможен только по успешному платежу.")

    refund = Refund(payment_id=payment.payment_id, amount_minor=payment.amount_minor,
                    status="succeeded", reason=request.reason)
    payment.status = "refunded"
    session.add(refund)
    session.add(payment)
    session.commit()
    session.refresh(refund)
    return {"message": "Возврат выполнен.", "refund_id": refund.refund_id,
            "status": refund.status}
