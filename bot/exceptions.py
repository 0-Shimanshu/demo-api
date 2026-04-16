"""Project-specific exceptions."""


class TradingBotError(Exception):
    """Base error for the app."""


class ValidationError(TradingBotError):
    """Bad user input."""


class ConfigurationError(TradingBotError):
    """Missing runtime settings."""


class NetworkError(TradingBotError):
    """Binance could not be reached."""


class BinanceAPIError(TradingBotError):
    """Binance answered with an API error."""

    def __init__(self, message: str, *, status_code: int | None = None, code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
