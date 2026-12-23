from time import perf_counter

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db import SessionLocal
from app.main import app
from app.models import MenuItem, Restaurant
from app.seed import seed_sample_data


def add_restaurant(name: str, items: list[MenuItem]) -> int:
    with SessionLocal() as db:
        restaurant = Restaurant(name=name, menu_items=items)
        db.add(restaurant)
        db.commit()
        return restaurant.id


def count(model) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(model))


def test_list_restaurants_returns_id_and_name_without_token(client):
    restaurant_id = add_restaurant("Test Cafe", [])

    response = client.get("/restaurants")

    assert response.status_code == 200
    assert {"id": restaurant_id, "name": "Test Cafe"} in response.json()
    assert all(set(r) == {"id", "name"} for r in response.json())


def test_menu_returns_all_items_including_unavailable(client):
    restaurant_id = add_restaurant(
        "Test Cafe",
        [
            MenuItem(name="Tea", price_centimes=800, available=True),
            MenuItem(name="Soup", price_centimes=1500, available=False),
        ],
    )

    response = client.get(f"/restaurants/{restaurant_id}/menu")

    assert response.status_code == 200
    items = response.json()
    assert [(i["name"], i["price_centimes"], i["available"]) for i in items] == [
        ("Tea", 800, True),
        ("Soup", 1500, False),
    ]
    assert all(set(i) == {"id", "name", "price_centimes", "available"} for i in items)


def test_restaurant_without_items_has_empty_menu(client):
    restaurant_id = add_restaurant("Empty Cafe", [])

    response = client.get(f"/restaurants/{restaurant_id}/menu")

    assert response.status_code == 200
    assert response.json() == []


def test_unknown_restaurant_is_404(client):
    response = client.get("/restaurants/999999/menu")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


def test_sample_data_is_added_at_startup(client):
    assert count(Restaurant) > 0
    assert count(MenuItem) > 0


def test_restart_does_not_duplicate_sample_data(client):
    before = (count(Restaurant), count(MenuItem))

    with TestClient(app):  # runs startup again on the same database
        pass
    with SessionLocal() as db:
        seed_sample_data(db)

    assert (count(Restaurant), count(MenuItem)) == before


def test_menu_with_100_items_answers_in_under_200_ms(client):
    items = [MenuItem(name=f"Item {n}", price_centimes=1000 + n) for n in range(100)]
    restaurant_id = add_restaurant("Big Cafe", items)

    start = perf_counter()
    response = client.get(f"/restaurants/{restaurant_id}/menu")
    elapsed = perf_counter() - start

    assert response.status_code == 200
    assert len(response.json()) == 100
    assert elapsed < 0.2