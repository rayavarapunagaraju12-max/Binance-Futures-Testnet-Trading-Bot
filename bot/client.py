"""Thin wrapper around python-binance for the USDT-M Futures Testnet.

Keeping all direct SDK usage behind one class means the rest of the
app never needs to know it's talking to Binance specifically — handy
if the underlying exchange or SDK ever changes.
"""

import logging
import time
from typing import Callable, TypeVar

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceRequestException

from bot.config import Settings


DEFAULT_RECV_WINDOW_MS = 10_000
MAX_TRANSIENT_RETRIES = 2
RETRY_DELAY_SECONDS = 1
T = TypeVar("T")


class BinanceFuturesClient:
    """Wraps the Binance Futures Testnet REST API."""

    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        """Initialize the underlying SDK client in testnet mode.

        Args:
            settings: Loaded application settings containing API credentials.
            logger: Logger used to record requests, responses, and errors.
        """
        self._logger = logger
        self._client = Client(
            api_key=settings.api_key,
            api_secret=settings.api_secret,
            testnet=True,
        )
        self._sync_server_time()

    def _sync_server_time(self) -> None:
        """Align signed request timestamps with Binance Futures Testnet."""
        server_time = self._client.futures_time()["serverTime"]
        local_time = int(time.time() * 1000)
        self._client.timestamp_offset = server_time - local_time
        self._logger.info("Synced Binance server time offset: %sms", self._client.timestamp_offset)

    def _with_transient_retry(self, action_name: str, action: Callable[[], T]) -> T:
        """Retry temporary Binance gateway errors before surfacing failure."""
        for attempt in range(1, MAX_TRANSIENT_RETRIES + 2):
            try:
                return action()
            except BinanceAPIException as exc:
                if not _is_transient_gateway_error(exc) or attempt > MAX_TRANSIENT_RETRIES:
                    raise

                self._logger.warning(
                    "%s failed with temporary Binance error on attempt %s/%s: %s",
                    action_name,
                    attempt,
                    MAX_TRANSIENT_RETRIES + 1,
                    exc,
                )
                time.sleep(RETRY_DELAY_SECONDS)

        raise RuntimeError("Transient retry loop exited unexpectedly.")

    def place_market_order(self, symbol: str, side: str, quantity: float) -> dict:
        """Submit a MARKET order to the Futures Testnet.

        Args:
            symbol: Trading pair, e.g. "BTCUSDT".
            side: "BUY" or "SELL".
            quantity: Order quantity.

        Returns:
            The raw order response dict returned by Binance.
        """
        self._logger.info("Sending %s MARKET order for %s (qty=%s)", side, symbol, quantity)
        response = self._with_transient_retry(
            "MARKET order",
            lambda: self._client.futures_create_order(
                symbol=symbol,
                side=side,
                type="MARKET",
                quantity=quantity,
                recvWindow=DEFAULT_RECV_WINDOW_MS,
            ),
        )
        self._logger.info("Received response for %s MARKET order: %s", symbol, response)
        return response

    def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> dict:
        """Submit a LIMIT order (GTC) to the Futures Testnet.

        Args:
            symbol: Trading pair, e.g. "BTCUSDT".
            side: "BUY" or "SELL".
            quantity: Order quantity.
            price: Limit price.

        Returns:
            The raw order response dict returned by Binance.
        """
        self._logger.info(
            "Sending %s LIMIT order for %s (qty=%s, price=%s)", side, symbol, quantity, price
        )
        response = self._with_transient_retry(
            "LIMIT order",
            lambda: self._client.futures_create_order(
                symbol=symbol,
                side=side,
                type="LIMIT",
                timeInForce="GTC",
                quantity=quantity,
                price=price,
                recvWindow=DEFAULT_RECV_WINDOW_MS,
            ),
        )
        self._logger.info("Received response for %s LIMIT order: %s", symbol, response)
        return response


def _is_transient_gateway_error(exc: BinanceAPIException) -> bool:
    """Return True for temporary Binance gateway/server failures."""
    status_code = getattr(exc, "status_code", None)
    message = str(exc.message) if hasattr(exc, "message") else str(exc)
    normalized_message = message.lower()

    return bool(
        status_code and status_code >= 500
        or "<html" in normalized_message
        or "bad gateway" in normalized_message
        or "invalid json" in normalized_message
    )
