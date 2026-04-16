"""Input cleanup and validation helpers."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from .exceptions import ValidationError

ALLOWED_SIDES = {"BUY", "SELL"}
ALLOWED_TYPES = {"MARKET", "LIMIT"}
SYMBOL_SHAPE = re.compile(r"^[A-Z0-9]{5,20}$")


def clean_symbol(raw_symbol: str) -> str:
    symbol = raw_symbol.strip().upper()
    if not symbol:
        raise ValidationError("Symbol is required.")
    if not SYMBOL_SHAPE.fullmatch(symbol):
        raise ValidationError("Symbol must contain only uppercase letters and digits, for example BTCUSDT.")
    return symbol


def clean_side(raw_side: str) -> str:
    side = raw_side.strip().upper()
    if side not in ALLOWED_SIDES:
        raise ValidationError(f"Side must be one of: {', '.join(sorted(ALLOWED_SIDES))}.")
    return side


def clean_order_type(raw_order_type: str) -> str:
    order_type = raw_order_type.strip().upper()
    if order_type not in ALLOWED_TYPES:
        raise ValidationError(f"Order type must be one of: {', '.join(sorted(ALLOWED_TYPES))}.")
    return order_type


def read_positive_decimal(raw_value: str | None, field_name: str) -> Decimal:
    if raw_value is None or str(raw_value).strip() == "":
        raise ValidationError(f"{field_name} is required.")

    try:
        number = Decimal(str(raw_value))
    except InvalidOperation as exc:
        raise ValidationError(f"{field_name} must be a valid decimal number.") from exc

    if number <= 0:
        raise ValidationError(f"{field_name} must be greater than 0.")
    return number


def pick_limit_price(order_type: str, raw_price: str | None) -> Decimal | None:
    if order_type == "LIMIT":
        return read_positive_decimal(raw_price, "Price")
    if raw_price not in (None, ""):
        raise ValidationError("Price must not be provided for MARKET orders.")
    return None


def decimal_text(number: Decimal) -> str:
    trimmed = number.normalize()
    text = format(trimmed, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text
