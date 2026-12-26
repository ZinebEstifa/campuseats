import pytest

MINE = {"X-User-Id": "42"}
OTHER = {"X-User-Id": "7"}


def create_order(client, headers, menu_item_id=1, quantity=1):
    payload = {
        "restaurant_id": 1,
        "items": [{"menu_item_id": menu_item_id, "quantity": quantity}],
    }
    response = client.post("/orders", json=payload, headers=headers)
    assert response.status_code == 201
    return response.json()


def assert_error(response, status, code):
    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_list_returns_only_my_orders_newest_first(client):
    first = create_order(client, MINE, menu_item_id=1, quantity=2)
    create_order(client, OTHER)
    second = create_order(client, MINE, menu_item_id=2, quantity=1)

    response = client.get("/orders", headers=MINE)

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": second["id"],
            "status": "CREATED",
            "items": [
                {"menu_item_id": 2, "quantity": 1, "unit_price_centimes": 1200}
            ],
            "total_centimes": 1200,
        },
        {
            "id": first["id"],
            "status": "CREATED",
            "items": [
                {"menu_item_id": 1, "quantity": 2, "unit_price_centimes": 3500}
            ],
            "total_centimes": 7000,
        },
    ]


def test_user_with_no_orders_gets_empty_list(client):
    create_order(client, OTHER)

    response = client.get("/orders", headers=MINE)

    assert response.status_code == 200
    assert response.json() == []


def test_get_my_order(client):
    order = create_order(client, MINE)

    response = client.get(f"/orders/{order['id']}", headers=MINE)

    assert response.status_code == 200
    assert response.json() == order


def test_another_users_order_returns_404(client):
    order = create_order(client, OTHER)

    response = client.get(f"/orders/{order['id']}", headers=MINE)

    assert_error(response, 404, "ORDER_NOT_FOUND")


def test_unknown_order_returns_404(client):
    response = client.get("/orders/999", headers=MINE)

    assert_error(response, 404, "ORDER_NOT_FOUND")


@pytest.mark.parametrize("path", ["/orders", "/orders/1"])
def test_missing_user_id_returns_401(client, path):
    assert_error(client.get(path), 401, "UNAUTHORIZED")