import os

# Set before the app is imported: tests use SQLite in memory and a fixed secret.
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-secret-at-least-32-bytes-long!!"
os.environ["CATALOG_URL"] = "http://catalog.test"

import httpx  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.catalog_client import get_catalog_transport  # noqa: E402
from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


class FakeCatalog:
    """Stands in for the catalog service. Restaurant 1 is the only one."""

    def __init__(self):
        self.menu = [
            {"id": 1, "name": "Tacos", "price_centimes": 3500, "available": True},
            {"id": 2, "name": "Juice", "price_centimes": 1200, "available": True},
            {"id": 3, "name": "Soup", "price_centimes": 2000, "available": False},
        ]
        self.error = None  # exception to raise instead of answering
        self.response = None  # response to return instead of the menu
        self.requests = []

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.error is not None:
            raise self.error
        if self.response is not None:
            return self.response
        if request.url.path == "/restaurants/1/menu":
            return httpx.Response(200, json=self.menu)
        error = {"code": "RESTAURANT_NOT_FOUND", "message": "Does not exist."}
        return httpx.Response(404, json={"error": error})


@pytest.fixture()
def catalog():
    fake = FakeCatalog()
    transport = httpx.MockTransport(fake.handle)
    app.dependency_overrides[get_catalog_transport] = lambda: transport
    yield fake
    app.dependency_overrides.clear()


@pytest.fixture()
def client(catalog):
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c