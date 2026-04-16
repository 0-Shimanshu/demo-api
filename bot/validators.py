"""Input parsing helpers."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from .exceptions import ValidationError

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT"}
SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")


def parse_symbol(raw: str) -> str:
    symbol = raw.strip().upper()
    if not symbol:
        raise ValidationError("Symbol is required.")
    if not SYMBOL_RE.fullmatch(symbol):
        raise ValidationError("Symbol must look like BTCUSDT.")
    return symbol


def parse_side(raw: str) -> str:
    side = raw.strip().upper()
    if side not in VALID_SIDES:
        choices = ", ".join(sorted(VALID_SIDES))
        raise ValidationError(f"Side must be one of: {choices}.")
    return side


def parse_order_type(raw: str) -> str:
    order_type = raw.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        choices = ", ".join(sorted(VALID_ORDER_TYPES))
        raise ValidationError(f"Order type must be one of: {choices}.")
    return order_type


def parse_positive_number(raw: str | None, label: str) -> Decimal:
    if raw is None or str(raw).strip() == "":
        raise ValidationError(f"{label} is required.")

    try:
        value = Decimal(str(raw))
    except InvalidOperation as exc:
        raise ValidationError(f"{label} must be a valid number.") from exc

    if value <= 0:
        raise ValidationError(f"{label} must be greater than 0.")
    return value


def parse_price(order_type: str, raw: str | None) -> Decimal | None:
    if order_type == "LIMIT":
        return parse_positive_number(raw, "Price")
    if raw not in (None, ""):
        raise ValidationError("Price should only be sent with LIMIT orders.")
    return None


def format_number(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    return text.rstrip("0").rstrip(".") if "." in text else text
