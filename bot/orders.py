"""Order orchestration layer.

This module sits between the CLI and the Binance client. It converts
low-level SDK exceptions into a small set of well-defined outcomes so
the CLI never has to know about python-binance internals.
"""

import logging
from dataclasses import dataclass
from typing import Optional

from binance.exceptions import BinanceAPIException, BinanceRequestException
from requests.exceptions import ConnectionError, Timeout

from bot.client import BinanceFuturesClient
from bot.validators import OrderRequest


@dataclass(frozen=True)
class OrderResult:
    """Outcome of an order submission, success or failure."""

    success: bool
    order_id: Optional[int] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    error_title: Optional[str] = None
    error_detail: Optional[str] = None


class OrderService:
    """Submits validated orders and normalizes the outcome."""

    def __init__(self, client: BinanceFuturesClient, logger: logging.Logger) -> None:
        self._client = client
        self._logger = logger

    def submit(self, order: OrderRequest) -> OrderResult:
        """Submit a validated order to Binance and return the result.

        Args:
            order: A pre-validated OrderRequest.

        Returns:
            OrderResult describing success (with fill details) or
            failure (with a friendly title/detail pair).
        """
        try:
            if order.order_type == "MARKET":
                response = self._client.place_market_order(
                    symbol=order.symbol, side=order.side, quantity=order.quantity
                )
            else:
                response = self._client.place_limit_order(
                    symbol=order.symbol,
                    side=order.side,
                    quantity=order.quantity,
                    price=order.price,
                )

            self._logger.info("Order Success")
            return OrderResult(
                success=True,
                order_id=response.get("orderId"),
                status=response.get("status"),
                executed_qty=response.get("executedQty"),
                avg_price=response.get("avgPrice"),
            )

        except BinanceAPIException as exc:
            self._logger.error("Binance API error: %s", exc, exc_info=True)
            return OrderResult(
                success=False,
                error_title="API Error",
                error_detail=friendly_api_message(exc),
            )

        except BinanceRequestException as exc:
            self._logger.error("Binance request error: %s", exc, exc_info=True)
            return OrderResult(
                success=False,
                error_title="API Error",
                error_detail="The exchange rejected the request format. Please try again.",
            )

        except (ConnectionError, Timeout) as exc:
            self._logger.error("Network error: %s", exc, exc_info=True)
            return OrderResult(
                success=False,
                error_title="Network Error",
                error_detail="Could not reach Binance Testnet. Check your internet connection.",
            )

        except Exception as exc:  # noqa: BLE001 - last line of defense, always logged
            self._logger.error("Unexpected error: %s", exc, exc_info=True)
            return OrderResult(
                success=False,
                error_title="Unexpected Error",
                error_detail="Something went wrong while placing the order. See logs for details.",
            )


def friendly_api_message(exc: BinanceAPIException) -> str:
    """Translate common Binance error codes into plain-English messages."""
    code = getattr(exc, "code", None)
    status_code = getattr(exc, "status_code", None)
    message = str(exc.message) if hasattr(exc, "message") else str(exc)

    if status_code and status_code >= 500:
        return "Binance Futures Testnet is temporarily unavailable. Please try again later."

    if "<html" in message.lower() or "bad gateway" in message.lower():
        return "Binance Futures Testnet returned a temporary gateway error. Please try again later."

    if "invalid json" in message.lower():
        return "Binance returned an unreadable response. Please try again later."

    known_messages = {
        -2014: "Invalid API Key format.",
        -2015: "Invalid API Key, IP, or permissions for this action.",
        -1121: "Invalid trading symbol.",
        -1013: "Quantity does not meet the exchange's minimum order rules.",
        -4164: "Order quantity is below the minimum notional value.",
    }

    return known_messages.get(code, message)


_friendly_api_message = friendly_api_message
