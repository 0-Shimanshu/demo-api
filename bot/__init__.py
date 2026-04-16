"""Trading bot package for Binance Futures Testnet."""

from .client import BinanceFuturesGateway
from .exceptions import (
    BinanceAPIError,
    ConfigurationError,
    NetworkError,
    TradingBotError,
    ValidationError,
)
from .orders import OrderDraft, submit_order

__all__ = [
    "BinanceAPIError",
    "BinanceFuturesGateway",
    "ConfigurationError",
    "NetworkError",
    "OrderDraft",
    "TradingBotError",
    "ValidationError",
    "submit_order",
]
