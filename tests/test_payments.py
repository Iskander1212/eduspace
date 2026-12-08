"""Тесты Payment Service: UC-04 (оплата и возврат), идемпотентность."""
import pytest

OK_CARD = "4276 5000 1234 5678"
DECLINE_CARD = "4000 0000 0000 0002"


async def _pay(client, order="order-1", amount=499000, card=OK_CARD):
    return await client.post("/payment/create", json={
        "user_id": 1, "order_id": order, "amount_minor": amount,
        "card_number": card})


@pytest.mark.asyncio
async def test_payment_succeeds_with_test_card(client_factory):
    async with client_factory("payment") as client:
        response = await _pay(client)
        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "succeeded"
        assert body["payment_id"] == 1


@pytest.mark.asyncio
async def test_declined_card_returns_402_and_saves_failed(client_factory):
    """Альтернативный поток A1: шлюз отказал — платёж сохранён как failed."""
    async with client_factory("payment") as client:
        response = await _pay(client, card=DECLINE_CARD)
        assert response.status_code == 402
        assert response.json()["detail"] == "Платёж отклонён провайдером."

        payment = await client.get("/payment/1")
        assert payment.json()["status"] == "failed"


@pytest.mark.asyncio
async def test_idempotency_key_prevents_duplicate(client_factory):
    """Повтор с тем же order_id не создаёт второй платёж."""
    async with client_factory("payment") as client:
        first = await _pay(client)
        second = await _pay(client)
        assert first.json()["payment_id"] == second.json()["payment_id"]
        assert "идемпотентный повтор" in second.json()["message"]
        history = await client.get("/payment/history/1")
        assert len(history.json()) == 1


@pytest.mark.asyncio
async def test_amount_must_be_positive(client_factory):
    async with client_factory("payment") as client:
        response = await _pay(client, amount=0)
        assert response.status_code == 422


@pytest.mark.asyncio
async def test_refund_lifecycle(client_factory):
    """Возврат возможен только по успешному платежу и только один раз."""
    async with client_factory("payment") as client:
        await _pay(client)
        refund = await client.post("/payment/refund",
                                   json={"payment_id": 1, "reason": "Отказ слушателя"})
        assert refund.status_code == 201
        assert refund.json()["status"] == "succeeded"
        assert (await client.get("/payment/1")).json()["status"] == "refunded"

        again = await client.post("/payment/refund",
                                  json={"payment_id": 1, "reason": "Повтор"})
        assert again.status_code == 409


@pytest.mark.asyncio
async def test_refund_declined_payment_returns_409(client_factory):
    async with client_factory("payment") as client:
        await _pay(client, card=DECLINE_CARD)
        response = await client.post("/payment/refund", json={"payment_id": 1})
        assert response.status_code == 409
        assert (await client.post("/payment/refund",
                                  json={"payment_id": 77})).status_code == 404
