import pytest

from orderkit.llm import LLMOutputError, parse_extracted_order


def test_valid_llm_json_is_parsed():
    raw = (
        '{"customer_name": "Priya", '
        '"items": [{"name": "Mug", "quantity": 2, "unit_price": "8.50"}]}'
    )

    result = parse_extracted_order(raw)

    assert result.customer_name == "Priya"
    assert result.customer_email is None
    assert result.items[0].quantity == 2


def test_missing_optional_fields_are_fine():
    raw = '{"customer_name": "Priya", "items": [{"name": "Mug", "quantity": 1}]}'

    result = parse_extracted_order(raw)

    assert result.items[0].unit_price is None


def test_error_message_names_the_bad_field():
    raw = '{"customer_name": "Priya", "items": [{"name": "Mug", "quantity": 0}]}'

    with pytest.raises(LLMOutputError, match=r"items\.0\.quantity"):
        parse_extracted_order(raw)


def test_non_json_text_is_rejected():
    with pytest.raises(LLMOutputError):
        parse_extracted_order("Sure! Here is the order: Priya wants a mug.")


def test_missing_required_list_is_rejected():
    with pytest.raises(LLMOutputError, match="items"):
        parse_extracted_order('{"customer_name": "Priya"}')
