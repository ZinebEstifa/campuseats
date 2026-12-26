from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_ORDER_LINES = 50


class OrderItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    menu_item_id: int
    quantity: int = Field(ge=1, le=20)


class OrderIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    restaurant_id: int
    items: list[OrderItemIn] = Field(min_length=1, max_length=MAX_ORDER_LINES)

    @field_validator("items")
    @classmethod
    def no_duplicate_items(cls, items: list[OrderItemIn]) -> list[OrderItemIn]:
        if len({item.menu_item_id for item in items}) != len(items):
            raise ValueError("menu_item_id must not be repeated")
        return items


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    menu_item_id: int
    quantity: int
    unit_price_centimes: int


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    items: list[OrderItemOut]
    total_centimes: int