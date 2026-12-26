"""Attacks on the order service. Each test fails until the hole is closed."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

HEADERS = {"X-User-Id": "42"}
ONE_TACOS = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}]}


@pytest.fixture()
def attacker(client):
    """Like client, but a server crash shows up as a 500 response."""
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def test_huge_order_id_does_not_crash(attacker):
    response = attacker.get(f"/orders/{10**20}", headers=HEADERS)

    assert response.status_code in (404, 422)
    assert response.json()["error"]["code"] in ("ORDER_NOT_FOUND", "VALIDATION_ERROR")


def test_huge_field_name_is_not_echoed_back(attacker):
    payload = ONE_TACOS | {"a" * 1_000_000: 1}

    response = attacker.post("/orders", json=payload, headers=HEADERS)

    assert response.status_code == 422
    assert len(response.content) < 1000


def test_zero_total_order_is_not_created(attacker, catalog):
    catalog.menu[0]["price_centimes"] = 0

    response = attacker.post("/orders", json=ONE_TACOS, headers=HEADERS)

    assert response.status_code != 201
    assert attacker.get("/orders", headers=HEADERS).json() == []


def test_oversized_item_list_is_rejected_before_calling_catalog(attacker, catalog):
    items = [{"menu_item_id": i, "quantity": 1} for i in range(1, 1001)]

    response = attacker.post(
        "/orders", json={"restaurant_id": 1, "items": items}, headers=HEADERS
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert catalog.requests == []


def test_order_history_is_capped(attacker):
    for _ in range(101):
        created = attacker.post("/orders", json=ONE_TACOS, headers=HEADERS)
        assert created.status_code == 201

    response = attacker.get("/orders", headers=HEADERS)

    assert response.status_code == 200
    assert len(response.json()) <= 100