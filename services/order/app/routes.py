"""HTTP routes for the order service."""

import httpx
from fastapi import APIRouter, Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.catalog_client import fetch_menu, get_catalog_transport
from app.db import get_db
from app.errors import ApiError
from app.models import Order, OrderItem
from app.schemas import OrderIn, OrderOut

router = APIRouter(prefix="/orders")


def require_user_id(x_user_id: str | None = Header(default=None)) -> str:
    if not x_user_id:
        raise ApiError(401, "UNAUTHORIZED", "A logged-in user is required.")
    return x_user_id


@router.post(
    "",
    response_model=OrderOut,
    status_code=201,
    summary="Create an order",
    description=(
        "Creates an order for the logged-in user, using catalog's prices. "
        "Errors: 401 UNAUTHORIZED, 422 VALIDATION_ERROR, "
        "404 RESTAURANT_NOT_FOUND or MENU_ITEM_NOT_FOUND, "
        "409 ITEM_UNAVAILABLE, 503 CATALOG_UNAVAILABLE."
    ),
)
def create_order(
    order_in: OrderIn,
    user_id: str = Depends(require_user_id),
    db: Session = Depends(get_db),
    transport: httpx.BaseTransport | None = Depends(get_catalog_transport),
):
    menu = fetch_menu(order_in.restaurant_id, transport)

    items = []
    for line in order_in.items:
        menu_item = menu.get(line.menu_item_id)
        if menu_item is None:
            message = f"Menu item {line.menu_item_id} is not on this menu."
            raise ApiError(404, "MENU_ITEM_NOT_FOUND", message)
        if not menu_item.available:
            message = f"Menu item {line.menu_item_id} is not available."
            raise ApiError(409, "ITEM_UNAVAILABLE", message)
        items.append(
            OrderItem(
                menu_item_id=line.menu_item_id,
                quantity=line.quantity,
                unit_price_centimes=menu_item.price_centimes,
            )
        )

    order = Order(
        user_id=user_id,
        restaurant_id=order_in.restaurant_id,
        status="CREATED",
        total_centimes=sum(i.unit_price_centimes * i.quantity for i in items),
        items=items,
    )
    db.add(order)
    db.commit()
    return order


@router.get(
    "",
    response_model=list[OrderOut],
    summary="List my orders",
    description=(
        "Returns the logged-in user's orders, newest first. "
        "A user with no orders gets an empty list. "
        "Errors: 401 UNAUTHORIZED."
    ),
)
def list_orders(
    user_id: str = Depends(require_user_id),
    db: Session = Depends(get_db),
):
    query = (
        select(Order)
        .where(Order.user_id == user_id)
        .options(selectinload(Order.items))
        .order_by(Order.id.desc())
    )
    return db.scalars(query).all()


@router.get(
    "/{order_id}",
    response_model=OrderOut,
    summary="Get one of my orders",
    description=(
        "Returns one order of the logged-in user. "
        "Errors: 401 UNAUTHORIZED, 404 ORDER_NOT_FOUND (unknown id or another "
        "user's order), 422 VALIDATION_ERROR (id is not a number)."
    ),
)
def get_order(
    order_id: int,
    user_id: str = Depends(require_user_id),
    db: Session = Depends(get_db),
):
    query = (
        select(Order)
        .where(Order.id == order_id, Order.user_id == user_id)
        .options(selectinload(Order.items))
    )
    order = db.scalar(query)
    if order is None:
        raise ApiError(404, "ORDER_NOT_FOUND", f"Order {order_id} does not exist.")
    return order