from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MenuItem, Restaurant


def seed_sample_data(db: Session) -> None:
    """Adds sample restaurants, only when there are none yet."""
    if db.scalar(select(Restaurant.id).limit(1)) is not None:
        return

    db.add_all(
        [
            Restaurant(
                name="Campus Grill",
                menu_items=[
                    MenuItem(name="Chicken sandwich", price_centimes=2500),
                    MenuItem(name="Fries", price_centimes=1000),
                    MenuItem(name="Beef burger", price_centimes=3500, available=False),
                ],
            ),
            Restaurant(
                name="Library Cafe",
                menu_items=[
                    MenuItem(name="Mint tea", price_centimes=800),
                    MenuItem(name="Coffee", price_centimes=1200),
                ],
            ),
        ]
    )
    db.commit()