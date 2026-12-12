"""Order domain models.

Each model validates its data when created. Invalid input raises ValidationError
with the field path and a reason, so bad data never reaches the rest of the app.
"""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    computed_field,
    field_validator,
    model_validator,
)

OrderStatus = Literal["pending", "paid", "shipped", "cancelled"]


class Address(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    street: str = Field(min_length=3, max_length=200)
    city: str = Field(min_length=1, max_length=100)
    postal_code: str = Field(pattern=r"^[A-Za-z0-9 -]{3,10}$")
    country: str = Field(
        pattern=r"^[A-Za-z]{2}$",
        description="ISO 3166-1 alpha-2 country code, for example NL or IN",
    )

    @field_validator("country")
    @classmethod
    def normalize_country(cls, value: str) -> str:
        # A validator runs after the type and constraint checks.
        # Use it for transformations that built-in constraints cannot express.
        return value.upper()


class Customer(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    email: EmailStr  # Built-in email validation, no custom regex needed
    billing_address: Address
    shipping_address: Address | None = None


class OrderItem(BaseModel):
    sku: str = Field(pattern=r"^[A-Z0-9-]{3,20}$")
    name: str = Field(min_length=1, max_length=200)
    quantity: int = Field(ge=1, le=1000)
    # Decimal, not float, so money doesn't pick up rounding errors.
    unit_price: Decimal = Field(gt=0, max_digits=10, decimal_places=2)

    @computed_field
    @property
    def line_total(self) -> Decimal:
        # computed_field adds this value to model_dump() output.
        # It is calculated from other fields and is never passed in.
        return self.unit_price * self.quantity


class Order(BaseModel):
    order_id: str = Field(pattern=r"^ORD-\d{4,}$")
    customer: Customer
    items: list[OrderItem] = Field(min_length=1)
    status: OrderStatus = "pending"
    created_at: datetime
    discount_code: str | None = None

    @field_validator("items")
    @classmethod
    def skus_must_be_unique(cls, items: list[OrderItem]) -> list[OrderItem]:
        seen: set[str] = set()
        duplicates: set[str] = set()
        for item in items:
            if item.sku in seen:
                duplicates.add(item.sku)
            seen.add(item.sku)
        if duplicates:
            raise ValueError(f"duplicate SKUs: {', '.join(sorted(duplicates))}")
        return items

    @model_validator(mode="after")
    def shipped_orders_need_shipping_address(self) -> "Order":
        # A model validator sees all fields at once, so it can check rules
        # that involve more than one field.
        if self.status == "shipped" and self.customer.shipping_address is None:
            raise ValueError("shipped orders need a shipping address")
        return self

    @computed_field
    @property
    def total(self) -> Decimal:
        return sum((item.line_total for item in self.items), Decimal("0.00"))
