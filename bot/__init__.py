"""Trading bot package for Binance Futures Testnet."""

from .client import FuturesRestClient
from .exceptions import (
    BinanceAPIError,
    BinanceBotError,
    ConfigurationError,
    NetworkError,
    ValidationError,
)
from .orders import TradeTicket, place_trade

__all__ = [
    "BinanceAPIError",
    "BinanceBotError",
    "ConfigurationError",
    "FuturesRestClient",
    "NetworkError",
    "TradeTicket",
    "ValidationError",
    "place_trade",
]
