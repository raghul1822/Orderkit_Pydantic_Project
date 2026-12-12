from datetime import datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError

from orderkit.models import Address, Customer, Order, OrderItem


def make_address(**overrides) -> dict:
    data = {"street": "12 Anna Salai", "city": "Chennai", "postal_code": "600002", "country": "IN"}
    return {**data, **overrides}


def make_order(**overrides) -> dict:
    data = {
        "order_id": "ORD-10042",
        "created_at": "2026-12-10T09:30:00",
        "customer": {
            "name": "Priya Nair",
            "email": "priya@example.com",
            "billing_address": make_address(),
        },
        "items": [
            {"sku": "BOOK-101", "name": "Pydantic Notes", "quantity": 2, "unit_price": "19.99"},
            {"sku": "MUG-007", "name": "Coffee Mug", "quantity": 1, "unit_price": "8.50"},
        ],
    }
    return {**data, **overrides}


def test_valid_order_builds_and_computes_total():
    order = Order.model_validate(make_order())

    assert order.total == Decimal("48.48")
    assert order.status == "pending"
    assert isinstance(order.created_at, datetime)


def test_string_prices_are_coerced_to_decimal():
    order = Order.model_validate(make_order())

    assert isinstance(order.items[0].unit_price, Decimal)


def test_customer_name_is_stripped_and_country_is_uppercased():
    order = Order.model_validate(make_order())

    assert order.customer.name == "Priya Nair"
    assert order.customer.billing_address.country == "IN"


def test_model_dump_includes_computed_total():
    dumped = Order.model_validate(make_order()).model_dump(mode="json")

    assert dumped["total"] == "48.48"
    assert dumped["items"][0]["line_total"] == "39.98"


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("quantity", 0, "greater than or equal to 1"),
        ("quantity", "many", "valid integer"),
        ("unit_price", "-5", "greater than 0"),
    ],
)
def test_bad_item_fields_are_rejected(field, value, message):
    item = {"sku": "BOOK-101", "name": "Notes", "quantity": 1, "unit_price": "10.00", field: value}

    with pytest.raises(ValidationError, match=message):
        OrderItem.model_validate(item)


def test_bad_email_is_rejected():
    customer = {
        "name": "Sam",
        "email": "sam-at-example",
        "billing_address": make_address(),
    }

    with pytest.raises(ValidationError, match="valid email"):
        Customer.model_validate(customer)


def test_order_id_format_is_enforced():
    with pytest.raises(ValidationError, match="string_pattern_mismatch"):
        Order.model_validate(make_order(order_id="10042"))


def test_duplicate_skus_are_rejected():
    items = [
        {"sku": "BOOK-101", "name": "A", "quantity": 1, "unit_price": "5.00"},
        {"sku": "BOOK-101", "name": "B", "quantity": 2, "unit_price": "5.00"},
    ]

    with pytest.raises(ValidationError, match="duplicate SKUs: BOOK-101"):
        Order.model_validate(make_order(items=items))


def test_shipped_order_needs_shipping_address():
    with pytest.raises(ValidationError, match="shipped orders need a shipping address"):
        Order.model_validate(make_order(status="shipped"))


def test_shipped_order_with_shipping_address_is_accepted():
    customer = {
        "name": "Priya Nair",
        "email": "priya@example.com",
        "billing_address": make_address(),
        "shipping_address": make_address(street="7 Beach Road"),
    }
    order = Order.model_validate(make_order(status="shipped", customer=customer))

    assert order.status == "shipped"


def test_unknown_status_is_rejected():
    with pytest.raises(ValidationError):
        Order.model_validate(make_order(status="lost"))


def test_address_models_can_be_used_directly():
    address = Address.model_validate(make_address(country="nl"))

    assert address.country == "NL"
