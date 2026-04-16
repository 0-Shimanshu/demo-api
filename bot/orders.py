"""Order models and response formatting."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from .client import BinanceFuturesGateway
from .validators import format_number


@dataclass(slots=True)
class OrderDraft:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    time_in_force: str = "GTC"

    def payload(self) -> dict[str, str]:
        data = {
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type,
            "quantity": format_number(self.quantity),
            "newOrderRespType": "RESULT",
        }
        if self.order_type == "LIMIT" and self.price is not None:
            data["price"] = format_number(self.price)
            data["timeInForce"] = self.time_in_force
        return data

    def summary(self) -> dict[str, str]:
        summary = {
            "symbol": self.symbol,
            "side": self.side,
            "order_type": self.order_type,
            "quantity": format_number(self.quantity),
        }
        if self.price is not None:
            summary["price"] = format_number(self.price)
        return summary


def submit_order(
    gateway: BinanceFuturesGateway,
    draft: OrderDraft,
    *,
    test_only: bool = False,
) -> dict[str, Any]:
    if test_only:
        gateway.test_order(draft.payload())
        return {"status": "TEST_ACCEPTED", "executedQty": "0", "avgPrice": None}

    response = gateway.place_order(draft.payload())
    return maybe_refresh_order(gateway, draft, response)


def maybe_refresh_order(
    gateway: BinanceFuturesGateway,
    draft: OrderDraft,
    response: dict[str, Any],
) -> dict[str, Any]:
    order_id = response.get("orderId")
    if not order_id:
        return response

    if _non_zero(response.get("avgPrice")) and _non_zero(response.get("executedQty")):
        return response

    try:
        latest = gateway.get_order(draft.symbol, int(order_id))
    except Exception:
        return response

    merged = dict(response)
    merged.update(latest)
    return merged


def format_exchange_reply(reply: dict[str, Any], *, test_only: bool = False) -> dict[str, str]:
    if test_only:
        return {
            "orderId": "N/A",
            "status": "TEST_ACCEPTED",
            "executedQty": "0",
            "avgPrice": "N/A",
        }

    return {
        "orderId": str(reply.get("orderId", "N/A")),
        "status": str(reply.get("status", "N/A")),
        "executedQty": str(reply.get("executedQty", "N/A")),
        "avgPrice": _best_avg_price(reply),
    }


def _best_avg_price(reply: dict[str, Any]) -> str:
    avg_price = reply.get("avgPrice")
    if _non_zero(avg_price):
        return str(avg_price)

    executed_qty = reply.get("executedQty")
    cum_quote = reply.get("cumQuote")
    if not (_non_zero(executed_qty) and _non_zero(cum_quote)):
        return "N/A"

    try:
        qty = Decimal(str(executed_qty))
        quote = Decimal(str(cum_quote))
    except InvalidOperation:
        return "N/A"

    if qty == 0:
        return "N/A"

    return format_number(quote / qty)


def _non_zero(value: Any) -> bool:
    if value in (None, ""):
        return False
    try:
        return Decimal(str(value)) != 0
    except (InvalidOperation, ValueError):
        return True
