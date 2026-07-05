"""Centralized logging setup.

Every meaningful event in the bot's lifecycle (startup, API calls,
order outcomes, validation failures, exceptions) is written to
logs/trading.log with a timestamp and level. Console output stays
clean and user-facing; the log file carries the full technical detail.
"""

import logging
from pathlib import Path


def setup_logger(log_file: Path, name: str = "trading_bot") -> logging.Logger:
    """Create and configure the application logger.

    Args:
        log_file: Path to the log file that should receive all records.
        name: Logger name, useful when multiple modules log independently.

    Returns:
        A configured Logger instance that writes to `log_file`.
    """
    logger = logging.getLogger(name)

    # Avoid duplicate handlers if setup_logger is called more than once
    # (e.g. during tests or interactive CLI re-entry).
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        fmt="%(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    return logger
