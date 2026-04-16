"""Logging helpers for the CLI."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def setup_logger(log_file: str = "logs/trading_bot.log") -> tuple[logging.Logger, Path]:
    """Return a shared logger and the resolved log path."""
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    resolved = log_path.resolve()
    attached_files = {
        Path(getattr(handler, "baseFilename", "")).resolve()
        for handler in logger.handlers
        if hasattr(handler, "baseFilename")
    }

    if resolved not in attached_files:
        handler = RotatingFileHandler(
            log_path,
            maxBytes=1_000_000,
            backupCount=3,
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(handler)

    return logger, resolved
