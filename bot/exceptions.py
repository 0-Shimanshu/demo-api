"""Custom exceptions for the trading bot."""


class BinanceBotError(Exception):
    """Base exception for trading bot failures."""


class ValidationError(BinanceBotError):
    """Raised when CLI input is invalid."""


class ConfigurationError(BinanceBotError):
    """Raised when required runtime configuration is missing."""


class NetworkError(BinanceBotError):
    """Raised when the Binance API cannot be reached."""


class BinanceAPIError(BinanceBotError):
    """Raised when Binance returns an API error."""

    def __init__(self, message: str, *, status_code: int | None = None, code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
