from decimal import Decimal, InvalidOperation
from fastapi import HTTPException


def calculate_quantity(dimensions: dict[str, Decimal]) -> Decimal:
    """Quantity is the product of positive dimensions (e.g. length × width × count)."""
    if not dimensions or len(dimensions) > 8:
        raise HTTPException(status_code=422, detail="Provide between 1 and 8 dimensions")
    quantity = Decimal("1")
    for name, value in dimensions.items():
        if not name or len(name) > 50:
            raise HTTPException(status_code=422, detail="Dimension names must contain 1-50 characters")
        try:
            factor = Decimal(str(value))
        except (InvalidOperation, ValueError) as exc:
            raise HTTPException(status_code=422, detail=f"Dimension '{name}' must be numeric") from exc
        if not factor.is_finite() or factor <= 0 or factor.adjusted() > 13:
            raise HTTPException(status_code=422, detail=f"Dimension '{name}' must be positive, finite, and within supported precision")
        quantity *= factor
    try:
        quantity = quantity.quantize(Decimal("0.0001"))
    except InvalidOperation as exc:
        raise HTTPException(status_code=422, detail="Calculated quantity exceeds supported precision") from exc
    if quantity <= 0 or quantity.adjusted() > 13:
        raise HTTPException(status_code=422, detail="Calculated quantity must fit the supported 18,4 decimal range")
    return quantity
