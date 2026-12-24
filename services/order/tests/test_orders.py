import httpx
import pytest
from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Order, OrderItem

HEADERS = {"X-User-Id": "42"}


def body(*items, restaurant_id=1):
    return {
        "restaurant_id": restaurant_id,
        "items": [{"menu_item_id": i, "quantity": q} for i, q in items],
    }


def post(client, payload, headers=HEADERS):
    return client.post("/orders", json=payload, headers=headers)


def saved_rows():
    with SessionLocal() as db:
        orders = db.scalar(select(func.count()).select_from(Order))
        items = db.scalar(select(func.count()).select_from(OrderItem))
        return orders + items


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert saved_rows() == 0


def test_create_order_uses_catalog_prices(client, catalog):
    response = post(client, body((1, 2), (2, 1)))

    assert response.status_code == 201
    data = response.json()
    assert data == {
        "id": data["id"],
        "status": "CREATED",
        "items": [
            {"menu_item_id": 1, "quantity": 2, "unit_price_centimes": 3500},
            {"menu_item_id": 2, "quantity": 1, "unit_price_centimes": 1200},
        ],
        "total_centimes": 8200,
    }
    url = str(catalog.requests[0].url)
    assert url == "http://catalog.test/restaurants/1/menu"
    with SessionLocal() as db:
        order = db.get(Order, data["id"])
        assert order.user_id == "42"
        assert order.total_centimes == 8200


@pytest.mark.parametrize("field", ["price_centimes", "unit_price_centimes"])
def test_client_item_price_is_rejected(client, field):
    payload = body((1, 1))
    payload["items"][0][field] = 1
    assert_error(post(client, payload), 422, "VALIDATION_ERROR")


def test_client_total_is_rejected(client):
    payload = body((1, 1)) | {"total_centimes": 1}
    assert_error(post(client, payload), 422, "VALIDATION_ERROR")


def test_missing_user_id_returns_401(client):
    response = post(client, body((1, 1)), headers={})
    assert_error(response, 401, "UNAUTHORIZED")


@pytest.mark.parametrize(
    "items",
    [[], [(1, 0)], [(1, 21)], [(1, 1), (1, 2)]],
    ids=["empty", "quantity_0", "quantity_21", "duplicate"],
)
def test_invalid_items_return_422(client, items):
    assert_error(post(client, body(*items)), 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("quantity", [1, 20])
def test_quantity_limits_are_accepted(client, quantity):
    assert post(client, body((1, quantity))).status_code == 201


def test_unknown_restaurant_returns_404(client):
    response = post(client, body((1, 1), restaurant_id=99))
    assert_error(response, 404, "RESTAURANT_NOT_FOUND")


def test_item_not_on_menu_returns_404(client):
    response = post(client, body((1, 1), (99, 1)))
    assert_error(response, 404, "MENU_ITEM_NOT_FOUND")


def test_unavailable_item_returns_409(client):
    response = post(client, body((1, 1), (3, 1)))
    assert_error(response, 409, "ITEM_UNAVAILABLE")


@pytest.mark.parametrize(
    "failure",
    [httpx.ConnectError("refused"), httpx.ReadTimeout("slow")],
    ids=["unreachable", "timeout"],
)
def test_catalog_request_failure_returns_503(client, catalog, failure):
    catalog.error = failure
    response = post(client, body((1, 1)))
    assert_error(response, 503, "CATALOG_UNAVAILABLE")


@pytest.mark.parametrize(
    "bad_response",
    [
        httpx.Response(500),
        httpx.Response(404, json={"error": {"code": "NOT_FOUND"}}),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"unexpected": True}),
    ],
    ids=["server_error", "wrong_404", "not_json", "wrong_shape"],
)
def test_bad_catalog_response_returns_503(client, catalog, bad_response):
    catalog.response = bad_response
    response = post(client, body((1, 1)))
    assert_error(response, 503, "CATALOG_UNAVAILABLE")