"""Run with: uv run python examples/demo.py"""

from pydantic import ValidationError

from orderkit import LLMOutputError, Order, get_settings, parse_extracted_order
from orderkit.llm import format_validation_errors

VALID_ORDER = {
    "order_id": "ORD-10042",
    "created_at": "2026-12-10T09:30:00",
    "customer": {
        "name": "  Raghul A ",
        "email": "raghul@example.com",
        "billing_address": {
            "street": "12 Anna Salai",
            "city": "Chennai",
            "postal_code": "600002",
            "country": "in",
        },
    },
    "items": [
        {"sku": "BOOK-101", "name": "Pydantic Notes", "quantity": 2, "unit_price": "19.99"},
        {"sku": "MUG-007", "name": "Coffee Mug", "quantity": 1, "unit_price": "8.50"},
    ],
}

# Realistic API garbage: quantity as text, a bad SKU, a bad country code, and a bad date.
BROKEN_ORDER = {
    "order_id": "ORD-10043",
    "created_at": "yesterday",
    "customer": {
        "name": "Smith",
        "email": "smith@example.com",
        "billing_address": {
            "street": "1 Main",
            "city": "Pune",
            "postal_code": "411001",
            "country": "IND",
        },
    },
    "items": [
        {"sku": "book 101", "name": "Pydantic Notes", "quantity": "many", "unit_price": "19.99"}
    ],
}


def main() -> None:
    settings = get_settings()
    print(f"Log level: {settings.log_level}")
    print(f"API key:   {settings.openai_api_key}")  # SecretStr prints as asterisks

    order = Order.model_validate(VALID_ORDER)
    print(f"\nOrder {order.order_id} for {order.customer.name!r}")
    print(f"Total: {order.total}")
    print(order.model_dump(mode="json")["total"])

    print("\nBroken order:")
    try:
        Order.model_validate(BROKEN_ORDER)
    except ValidationError as exc:
        print(format_validation_errors(exc))

    print("\nLLM output, valid:")
    extracted = parse_extracted_order(
        '{"customer_name": "Raghul", "items": [{"name": "Mug", "quantity": 2}]}'
    )
    print(extracted)

    print("\nLLM output, invalid:")
    try:
        parse_extracted_order(
            '{"customer_name": "Raghul", "items": [{"name": "Mug", "quantity": 0}]}'
        )
    except LLMOutputError as exc:
        print(exc)


if __name__ == "__main__":
    main()
