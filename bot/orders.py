"""Order payload and response helpers."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from .client import FuturesRestClient
from .validators import decimal_text


@dataclass(slots=True)
class TradeTicket:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    tif: str = "GTC"

    def to_exchange_fields(self) -> dict[str, str]:
        fields = {
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type,
            "quantity": decimal_text(self.quantity),
            "newOrderRespType": "RESULT",
        }
        if self.order_type == "LIMIT" and self.price is not None:
            fields["price"] = decimal_text(self.price)
            fields["timeInForce"] = self.tif
        return fields

    def summary(self) -> dict[str, str]:
        view = {
            "symbol": self.symbol,
            "side": self.side,
            "order_type": self.order_type,
            "quantity": decimal_text(self.quantity),
        }
        if self.price is not None:
            view["price"] = decimal_text(self.price)
        return view


def place_trade(
    client: FuturesRestClient,
    ticket: TradeTicket,
    *,
    exchange_test: bool = False,
) -> dict[str, Any]:
    if exchange_test:
        client.dry_check_order(ticket.to_exchange_fields())
        return {
            "symbol": ticket.symbol,
            "status": "TEST_ACCEPTED",
            "executedQty": "0",
            "avgPrice": None,
        }

    first_reply = client.submit_order(ticket.to_exchange_fields())
    return fill_in_trade_details(client, ticket, first_reply)


def fill_in_trade_details(
    client: FuturesRestClient,
    ticket: TradeTicket,
    first_reply: dict[str, Any],
) -> dict[str, Any]:
    order_id = first_reply.get("orderId")
    if not order_id:
        return first_reply

    if has_real_value(first_reply.get("avgPrice")) and has_real_value(first_reply.get("executedQty")):
        return first_reply

    try:
        latest = client.fetch_order(ticket.symbol, int(order_id))
    except Exception:
        return first_reply

    merged = dict(first_reply)
    merged.update(latest)
    return merged


def build_receipt(reply: dict[str, Any], *, exchange_test: bool = False) -> dict[str, str]:
    if exchange_test:
        return {
            "orderId": "N/A",
            "status": "TEST_ACCEPTED",
            "executedQty": "0",
            "avgPrice": "N/A",
        }

    avg_price = reply.get("avgPrice")
    if not has_real_value(avg_price):
        avg_price = infer_average_price(reply)

    return {
        "orderId": str(reply.get("orderId", "N/A")),
        "status": str(reply.get("status", "N/A")),
        "executedQty": str(reply.get("executedQty", "N/A")),
        "avgPrice": str(avg_price if avg_price is not None else "N/A"),
    }


def infer_average_price(reply: dict[str, Any]) -> str | None:
    filled = reply.get("executedQty")
    spent = reply.get("cumQuote")
    if not (has_real_value(filled) and has_real_value(spent)):
        return None

    try:
        filled_amount = Decimal(str(filled))
        spent_amount = Decimal(str(spent))
    except InvalidOperation:
        return None

    if filled_amount == 0:
        return None

    return decimal_text(spent_amount / filled_amount)


def has_real_value(value: Any) -> bool:
    if value in (None, ""):
        return False
    try:
        return Decimal(str(value)) != 0
    except (InvalidOperation, ValueError):
        return True
