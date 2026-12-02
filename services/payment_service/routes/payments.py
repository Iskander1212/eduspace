"""Маршруты Payment Service (MongoDB): оплата, идемпотентность, возврат."""
import uuid
from typing import List

from beanie import PydanticObjectId
from fastapi import APIRouter, HTTPException

from services.payment_service.database.connection import Database
from services.payment_service.models.payments import (
    Payment, PaymentCreate, RefundCreate, RefundItem,
)

payment_router = APIRouter(tags=["Payment Service (MongoDB)"])
payment_database = Database(Payment)

DECLINE_CARD = "4000 0000 0000 0002"        # тестовая карта: отказ шлюза
SUCCESS_CARDS = {"4276 5000 1234 5678", "4242 4242 4242 4242"}


@payment_router.post("/create", status_code=201)
async def create_payment(payload: PaymentCreate) -> dict:
    """Оплата заказа. A2 — повтор с тем же idempotency_key не создаёт второй документ."""
    key = payload.idempotency_key or payload.order_id
    existing = await Payment.find_one(Payment.idempotency_key == key)
    if existing:
        return {"message": "Платёж уже создан (идемпотентный повтор).",
                "payment_id": str(existing.id), "status": existing.status}

    card = (payload.card_number or "").replace(" ", "")
    declined = card.endswith("0002")
    payment = Payment(
        user_id=payload.user_id,
        order_id=payload.order_id,
        amount_minor=payload.amount_minor,
        currency=payload.currency,
        idempotency_key=key,
        status="failed" if declined else "succeeded",
        provider_payment_id="" if declined else "prov_" + uuid.uuid4().hex[:10],
    )
    await payment_database.save(payment)
    if declined:
        raise HTTPException(status_code=402, detail="Платёж отклонён провайдером.")
    return {"message": "Оплата проведена.", "payment_id": str(payment.id),
            "status": payment.status}


@payment_router.get("/{id}", response_model=Payment)
async def get_payment(id: PydanticObjectId) -> Payment:
    payment = await payment_database.get(id)
    if not payment:
        raise HTTPException(status_code=404, detail="Платёж не найден в MongoDB.")
    return payment


@payment_router.get("/history/{user_id}", response_model=List[Payment])
async def payment_history(user_id: str) -> List[Payment]:
    """История платежей пользователя (фильтр по вложенному полю user_id)."""
    return await Payment.find(Payment.user_id == user_id).to_list()


@payment_router.post("/{id}/refund")
async def refund_payment(id: PydanticObjectId, body: RefundCreate) -> dict:
    """Возврат средств: A3 — повторный возврат по тому же платежу запрещён (409)."""
    payment = await payment_database.get(id)
    if not payment:
        raise HTTPException(status_code=404, detail="Платёж не найден в MongoDB.")
    if payment.status != "succeeded":
        raise HTTPException(status_code=409,
                            detail="Возврат возможен только по успешному платежу.")
    if payment.refunds:
        raise HTTPException(status_code=409,
                            detail="Возврат по этому платежу уже выполнен.")
    payment.refunds.append(RefundItem(
        refund_id="ref_" + uuid.uuid4().hex[:8],
        amount_minor=payment.amount_minor,
        reason=body.reason or "Возврат по запросу студента",
    ))
    payment.status = "refunded"
    await payment.save()
    return {"message": "Возврат выполнен.", "refund_id": payment.refunds[0].refund_id,
            "status": "succeeded"}


@payment_router.delete("/delete/{id}")
async def delete_payment(id: PydanticObjectId) -> dict:
    if not await payment_database.delete(id):
        raise HTTPException(status_code=404, detail="Платёж не найден в MongoDB.")
    return {"message": "Платёж удалён из MongoDB."}
