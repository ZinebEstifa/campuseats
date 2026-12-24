"""REST calls to the catalog service."""

import logging
import os

import httpx
from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from app.errors import ApiError

TIMEOUT_SECONDS = 3.0  # shorter than the gateway's 10 seconds

logger = logging.getLogger(__name__)


class CatalogMenuItemIn(BaseModel):
    id: int
    price_centimes: int = Field(strict=True, ge=0)
    available: bool


menu_adapter = TypeAdapter(list[CatalogMenuItemIn])


def get_catalog_transport() -> httpx.BaseTransport | None:
    """None means real network calls. Tests override this."""
    return None


def _unavailable(reason: str) -> ApiError:
    logger.warning("service=order event=catalog_unavailable reason=%s", reason)
    return ApiError(503, "CATALOG_UNAVAILABLE", "The catalog is unavailable.")


def _error_code(response: httpx.Response) -> str | None:
    try:
        return response.json()["error"]["code"]
    except (ValueError, KeyError, TypeError):
        return None


def fetch_menu(
    restaurant_id: int, transport: httpx.BaseTransport | None = None
) -> dict[int, CatalogMenuItemIn]:
    """Returns the restaurant's menu, keyed by menu item id."""
    base_url = os.environ.get("CATALOG_URL", "http://catalog:8002").rstrip("/")
    url = f"{base_url}/restaurants/{restaurant_id}/menu"
    try:
        with httpx.Client(transport=transport, timeout=TIMEOUT_SECONDS) as client:
            response = client.get(url)
    except (httpx.HTTPError, httpx.InvalidURL) as exc:
        raise _unavailable("request_failed") from exc

    if response.status_code == 404 and _error_code(response) == "RESTAURANT_NOT_FOUND":
        message = f"Restaurant {restaurant_id} does not exist."
        raise ApiError(404, "RESTAURANT_NOT_FOUND", message)
    if response.status_code != 200:
        raise _unavailable(f"status_{response.status_code}")

    try:
        items = menu_adapter.validate_json(response.content)
    except ValidationError as exc:
        raise _unavailable("bad_body") from exc
    return {item.id: item for item in items}