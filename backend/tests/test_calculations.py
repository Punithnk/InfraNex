from decimal import Decimal
import pytest
from fastapi import HTTPException
from app.calculations.quantity import calculate_quantity


def test_quantity_is_product_quantized_to_four_decimal_places():
    assert calculate_quantity({"length": Decimal("1.2345"), "width": Decimal("2")}) == Decimal("2.4690")


@pytest.mark.parametrize("value", [Decimal("0"), Decimal("-1"), Decimal("NaN"), Decimal("Infinity")])
def test_invalid_measurement_dimensions_are_rejected(value):
    with pytest.raises(HTTPException):
        calculate_quantity({"length": value})


def test_quantity_rejects_underflow_and_numeric_overflow():
    with pytest.raises(HTTPException):
        calculate_quantity({"length": Decimal("0.00001")})
    with pytest.raises(HTTPException):
        calculate_quantity({"length": Decimal("100000000000000"), "width": Decimal("2")})
