# Orderkit_Pydantic_Project

![Python](https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white)
![Pydantic](https://img.shields.io/badge/pydantic-v2-E92063)
![uv](https://img.shields.io/badge/uv-package%20manager-DE5FE9)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?logoColor=black)

This is my learning project for Pydantic. I built it while working through a Pydantic crash course, then extended it with an order-processing domain, validated configuration, and parsing of structured LLM output. The code is tested and linted, and the tests run without an API key.

## What's inside

| Module | Purpose |
|---|---|
| `orderkit.models` | `Order`, `Customer`, `Address`, `OrderItem` with field rules and cross-field checks |
| `orderkit.config` | `Settings` read from `ORDERKIT_*` environment variables and `.env` |
| `orderkit.llm` | `ExtractedOrder` schema, JSON validation for any provider, and an OpenAI extraction call |

## Setup

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env   # then add your key, optional
```

## Run

```bash
uv run python examples/demo.py   # walk through valid and invalid data
uv run pytest                    # run the test suite
uv run ruff check .              # lint
uv run ruff format .             # format
```

The tests need no API key and make no network calls.

## Configuration

| Variable | Default | Notes |
|---|---|---|
| `ORDERKIT_DEBUG` | `false` | Accepts `true`, `false`, `yes`, `no`, `1`, `0` |
| `ORDERKIT_LOG_LEVEL` | `INFO` | One of `DEBUG`, `INFO`, `WARNING`, `ERROR` |
| `ORDERKIT_DATABASE_URL` | `sqlite:///orders.db` | |
| `ORDERKIT_OPENAI_API_KEY` | unset | Hidden in logs and `repr()` |
| `ORDERKIT_OPENAI_MODEL` | `gpt-4o-mini` | |
| `ORDERKIT_REQUEST_TIMEOUT` | `30` | Seconds, between 1 and 300 |

## Using the models

```python
from orderkit import Order

order = Order.model_validate(api_payload)  # raises ValidationError on bad data
print(order.total)  # computed from the items
```

## Using the LLM layer

```python
from orderkit import LLMOutputError, get_settings, parse_extracted_order
from orderkit.llm import extract_order

# Any provider: validate the JSON text you got back
try:
    result = parse_extracted_order(llm_text)
except LLMOutputError as exc:
    print(exc)  # e.g. "items.0.quantity: Input should be greater than or equal to 1"

# OpenAI: extract and validate in one call (needs ORDERKIT_OPENAI_API_KEY)
result = extract_order("Two mugs for Priya, priya@example.com", get_settings())
```

## Project layout

```
src/orderkit/    package code
tests/           pytest suite
examples/        runnable demo
```