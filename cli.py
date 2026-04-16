"""CLI entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys

from bot.client import BinanceFuturesGateway
from bot.exceptions import BinanceAPIError, ConfigurationError, NetworkError, ValidationError
from bot.logging_config import setup_logger
from bot.orders import OrderDraft, format_exchange_reply, submit_order
from bot.validators import parse_order_type, parse_positive_number, parse_price, parse_side, parse_symbol


def build_cli() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Place MARKET or LIMIT orders on Binance Futures Testnet.")
    parser.add_argument("--symbol", required=True, help="Trading pair, for example BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--order-type", required=True, help="MARKET or LIMIT")
    parser.add_argument("--quantity", required=True, help="Order quantity, for example 0.001")
    parser.add_argument("--price", help="Price for LIMIT orders")
    parser.add_argument(
        "--base-url",
        default=os.getenv("BINANCE_BASE_URL", "https://demo-fapi.binance.com"),
        help="Binance Futures testnet REST base URL",
    )
    parser.add_argument("--api-key", default=os.getenv("BINANCE_API_KEY"), help="Binance API key")
    parser.add_argument("--api-secret", default=os.getenv("BINANCE_API_SECRET"), help="Binance API secret")
    parser.add_argument("--log-file", default="logs/trading_bot.log", help="Log file path")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds")
    parser.add_argument("--recv-window", type=int, default=5000, help="Binance recvWindow in milliseconds")
    parser.add_argument("--dry-run", action="store_true", help="Skip Binance and use a local sample response")
    parser.add_argument(
        "--exchange-test",
        action="store_true",
        help="Let Binance validate the order without creating one",
    )
    return parser


def build_order(args: argparse.Namespace) -> OrderDraft:
    order_type = parse_order_type(args.order_type)
    return OrderDraft(
        symbol=parse_symbol(args.symbol),
        side=parse_side(args.side),
        order_type=order_type,
        quantity=parse_positive_number(args.quantity, "Quantity"),
        price=parse_price(order_type, args.price),
    )


def require_api_keys(args: argparse.Namespace) -> None:
    if args.dry_run:
        return
    if args.api_key and args.api_secret:
        return
    raise ConfigurationError(
        "API credentials are required. Use --api-key/--api-secret or set BINANCE_API_KEY and BINANCE_API_SECRET."
    )


def build_gateway(args: argparse.Namespace, logger) -> BinanceFuturesGateway:
    return BinanceFuturesGateway(
        api_key=args.api_key,
        api_secret=args.api_secret,
        base_url=args.base_url,
        timeout=args.timeout,
        recv_window=args.recv_window,
        logger=logger,
    )


def sample_reply(order: OrderDraft) -> dict[str, str | int]:
    if order.order_type == "MARKET":
        return {
            "symbol": order.symbol,
            "side": order.side,
            "type": order.order_type,
            "orderId": 123456789,
            "status": "FILLED",
            "executedQty": str(order.quantity),
            "avgPrice": "65000.5",
            "cumQuote": "65.0005",
        }

    return {
        "symbol": order.symbol,
        "side": order.side,
        "type": order.order_type,
        "orderId": 987654321,
        "status": "NEW",
        "executedQty": "0",
        "avgPrice": "0.0",
        "price": str(order.price),
    }


def show_json(title: str, payload: dict[str, str]) -> None:
    print(title)
    print(json.dumps(payload, indent=2))


def run_order(args: argparse.Namespace, logger) -> tuple[dict[str, str], str]:
    order = build_order(args)
    require_api_keys(args)

    logger.info("order_summary %s", json.dumps(order.summary(), sort_keys=True))
    show_json("Order Request Summary", order.summary())

    if args.dry_run:
        logger.info("run_mode local_sample")
        reply = sample_reply(order)
        return format_exchange_reply(reply), "Success: local sample completed."

    gateway = build_gateway(args, logger)
    test_only = bool(args.exchange_test)
    logger.info("run_mode %s", "exchange_test" if test_only else "live_order")
    reply = submit_order(gateway, order, test_only=test_only)

    if test_only:
        return format_exchange_reply(reply, test_only=True), "Success: Binance accepted the test order parameters. No live order was created."
    return format_exchange_reply(reply), "Success: order processed."


def main() -> int:
    args = build_cli().parse_args()
    logger, log_path = setup_logger(args.log_file)

    try:
        result, message = run_order(args, logger)
        logger.info("order_result %s", json.dumps(result, sort_keys=True))
        print()
        show_json("Order Response Details", result)
        print(f"\n{message} Log file: {log_path}")
        return 0
    except (ValidationError, ConfigurationError) as exc:
        logger.error("input_error message=%s", exc)
        print(f"Failure: {exc}", file=sys.stderr)
        return 2
    except BinanceAPIError as exc:
        logger.exception("binance_error status=%s code=%s message=%s", exc.status_code, exc.code, exc)
        print(f"Failure: Binance API error ({exc.code}): {exc}", file=sys.stderr)
        return 1
    except NetworkError as exc:
        logger.exception("network_error message=%s", exc)
        print(f"Failure: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("unexpected_error message=%s", exc)
        print(f"Failure: unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
