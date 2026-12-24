"""HTTP routes for the catalog service."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import MenuItem, Restaurant
from app.schemas import MenuItemOut, RestaurantOut

router = APIRouter(prefix="/restaurants")


@router.get(
    "",
    response_model=list[RestaurantOut],
    summary="List restaurants",
    description="Returns every restaurant with its id and name. No login needed.",
)
def list_restaurants(db: Session = Depends(get_db)):
    return db.scalars(select(Restaurant).order_by(Restaurant.id)).all()


@router.get(
    "/{restaurant_id}/menu",
    response_model=list[MenuItemOut],
    summary="Get a restaurant's menu",
    description=(
        "Returns all menu items, including unavailable ones. "
        "Returns 404 RESTAURANT_NOT_FOUND for an unknown restaurant."
    ),
)
def get_menu(restaurant_id: int, db: Session = Depends(get_db)):
    if db.get(Restaurant, restaurant_id) is None:
        raise ApiError(404, "RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} does not exist.")
    query = select(MenuItem).where(MenuItem.restaurant_id == restaurant_id).order_by(MenuItem.id)
    return db.scalars(query).all()