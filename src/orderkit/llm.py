"""Turn LLM output into validated Python objects.

Two paths:
- parse_extracted_order: validates JSON text from any provider. No network calls, easy to test.
- extract_order: asks OpenAI to return data matching ExtractedOrder, then validates it.
"""

from decimal import Decimal

from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

from orderkit.config import Settings


class LLMOutputError(ValueError):
    """Raised when model output can't be turned into the expected schema."""


class ExtractedItem(BaseModel):
    name: str = Field(description="Product name, as the customer wrote it")
    quantity: int = Field(ge=1, description="How many units the customer wants")
    unit_price: Decimal | None = Field(
        default=None,
        description="Price per unit, only if the message states one",
    )


class ExtractedOrder(BaseModel):
    # The field descriptions are sent to the model, so they act as instructions.
    customer_name: str = Field(description="Full name of the person placing the order")
    customer_email: str | None = Field(
        default=None,
        description="Email address, only if it appears in the message",
    )
    items: list[ExtractedItem] = Field(
        min_length=1,
        description="Every product the customer asked for",
    )


def format_validation_errors(exc: ValidationError) -> str:
    """Turn Pydantic's error list into one readable line per problem."""
    parts = []
    for error in exc.errors():
        location = ".".join(str(p) for p in error["loc"]) or "root"
        parts.append(f"{location}: {error['msg']}")
    return "; ".join(parts)


def parse_extracted_order(raw_text: str) -> ExtractedOrder:
    """Validate JSON text returned by any LLM provider.

    model_validate_json also rejects text that isn't valid JSON, so one except block covers both.
    """
    try:
        return ExtractedOrder.model_validate_json(raw_text)
    except ValidationError as exc:
        raise LLMOutputError(format_validation_errors(exc)) from exc


def extract_order(message: str, settings: Settings) -> ExtractedOrder:
    """Ask OpenAI to extract an order from a customer message. Requires an API key."""
    if settings.openai_api_key is None:
        raise LLMOutputError("ORDERKIT_OPENAI_API_KEY is not set")

    client = OpenAI(
        api_key=settings.openai_api_key.get_secret_value(),
        timeout=settings.request_timeout,
    )
    response = client.responses.parse(
        model=settings.openai_model,
        instructions=(
            "Extract the order from the customer's message. Use only facts the message states."
        ),
        input=message,
        text_format=ExtractedOrder,
    )
    if response.output_parsed is None:
        raise LLMOutputError("model returned no parsed output")
    return response.output_parsed
