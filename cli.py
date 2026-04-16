"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys

from bot.client import FuturesRestClient
from bot.exceptions import BinanceAPIError, ConfigurationError, NetworkError, ValidationError
from bot.logging_config import configure_logging
from bot.orders import TradeTicket, build_receipt, place_trade
from bot.validators import clean_order_type, clean_side, clean_symbol, pick_limit_price, read_positive_decimal


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USD-M)."
    )
    parser.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--order-type", required=True, help="MARKET or LIMIT")
    parser.add_argument("--quantity", required=True, help="Order quantity, e.g. 0.001")
    parser.add_argument("--price", help="Required for LIMIT orders")
    parser.add_argument(
        "--base-url",
        default=os.getenv("BINANCE_BASE_URL", "https://demo-fapi.binance.com"),
        help="Binance Futures testnet base URL",
    )
    parser.add_argument(
        "--api-key",
        default=os.getenv("BINANCE_API_KEY"),
        help="Binance API key. Defaults to BINANCE_API_KEY.",
    )
    parser.add_argument(
        "--api-secret",
        default=os.getenv("BINANCE_API_SECRET"),
        help="Binance API secret. Defaults to BINANCE_API_SECRET.",
    )
    parser.add_argument("--log-file", default="logs/trading_bot.log", help="Path to the log file.")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds.")
    parser.add_argument("--recv-window", type=int, default=5000, help="Binance recvWindow in milliseconds.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Skip the exchange and print a local sample response.",
    )
    parser.add_argument(
        "--exchange-test",
        action="store_true",
        help="Call Binance test-order endpoint so the exchange validates the request without creating an order.",
    )
    return parser


def build_ticket(args: argparse.Namespace) -> TradeTicket:
    order_type = clean_order_type(args.order_type)
    return TradeTicket(
        symbol=clean_symbol(args.symbol),
        side=clean_side(args.side),
        order_type=order_type,
        quantity=read_positive_decimal(args.quantity, "Quantity"),
        price=pick_limit_price(order_type, args.price),
    )


def require_credentials(args: argparse.Namespace) -> None:
    if args.dry_run:
        return
    if not args.api_key or not args.api_secret:
        raise ConfigurationError(
            "API credentials are required. Use --api-key/--api-secret or set "
            "BINANCE_API_KEY and BINANCE_API_SECRET."
        )


def open_client(args: argparse.Namespace, logger) -> FuturesRestClient:
    return FuturesRestClient(
        api_key=args.api_key,
        api_secret=args.api_secret,
        base_url=args.base_url,
        timeout=args.timeout,
        recv_window=args.recv_window,
        logger=logger,
    )


def local_sample(ticket: TradeTicket) -> dict[str, str | int | None]:
    if ticket.order_type == "MARKET":
        return {
            "symbol": ticket.symbol,
            "side": ticket.side,
            "type": ticket.order_type,
            "orderId": 123456789,
            "status": "FILLED",
            "executedQty": str(ticket.quantity),
            "avgPrice": "65000.5",
            "cumQuote": "65.0005",
        }

    return {
        "symbol": ticket.symbol,
        "side": ticket.side,
        "type": ticket.order_type,
        "orderId": 987654321,
        "status": "NEW",
        "executedQty": "0",
        "avgPrice": "0.0",
        "price": str(ticket.price),
    }


def print_request(ticket: TradeTicket) -> None:
    print("Order Request Summary")
    print(json.dumps(ticket.summary(), indent=2))


def print_receipt(receipt: dict[str, str]) -> None:
    print("\nOrder Response Details")
    print(json.dumps(receipt, indent=2))


def main() -> int:
    args = make_parser().parse_args()
    logger, log_path = configure_logging(args.log_file)

    try:
        ticket = build_ticket(args)
        require_credentials(args)

        logger.info("trade_ticket %s", json.dumps(ticket.summary(), sort_keys=True))
        print_request(ticket)

        if args.dry_run:
            logger.info("local_dry_run enabled=true")
            exchange_reply = local_sample(ticket)
        else:
            desk = open_client(args, logger)
            exchange_reply = place_trade(desk, ticket, exchange_test=args.exchange_test)

        receipt = build_receipt(exchange_reply, exchange_test=args.exchange_test)
        logger.info("trade_receipt %s", json.dumps(receipt, sort_keys=True))
        print_receipt(receipt)

        if args.exchange_test:
            print(f"\nSuccess: Binance accepted the test order parameters. No live order was created. Log file: {log_path}")
        else:
            print(f"\nSuccess: order processed. Log file: {log_path}")
        return 0

    except (ValidationError, ConfigurationError) as exc:
        logger.error("input_problem message=%s", exc)
        print(f"Failure: {exc}", file=sys.stderr)
        return 2
    except BinanceAPIError as exc:
        logger.exception("binance_problem status=%s code=%s message=%s", exc.status_code, exc.code, exc)
        print(f"Failure: Binance API error ({exc.code}): {exc}", file=sys.stderr)
        return 1
    except NetworkError as exc:
        logger.exception("network_problem message=%s", exc)
        print(f"Failure: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        logger.exception("unexpected_problem message=%s", exc)
        print(f"Failure: unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
