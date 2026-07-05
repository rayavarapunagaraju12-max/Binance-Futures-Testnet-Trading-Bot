"""Command-line interface for the trading bot.

Two ways to place an order:

  1. Direct flags, ideal for scripting:
     python main.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  2. Guided interactive menu, ideal for first-time users:
     python main.py interactive
"""

from pathlib import Path
from typing import Optional

from binance.exceptions import BinanceAPIException, BinanceRequestException
from requests.exceptions import ConnectionError, Timeout
import typer

from bot.config import ConfigError, get_settings
from bot.logging_config import setup_logger
from bot.client import BinanceFuturesClient
from bot.orders import OrderService, OrderResult, friendly_api_message
from bot.validators import ValidationError, validate_order

app = typer.Typer(
    name="trading-bot",
    help="Place BUY/SELL MARKET or LIMIT orders on the Binance Futures Testnet.",
    add_completion=False,
)


def _project_log_file() -> Path:
    """Return the default log file path without requiring API credentials."""
    log_dir = Path(__file__).resolve().parent.parent / "logs"
    log_dir.mkdir(exist_ok=True)
    return log_dir / "trading.log"


def _log_validation_failure(message: str) -> None:
    """Record validation failures even when configuration has not loaded yet."""
    logger = setup_logger(_project_log_file())
    logger.warning("Validation failure: %s", message)


def _build_order_service() -> Optional[OrderService]:
    """Load settings, configure logging, and wire up the OrderService.

    Returns:
        A ready-to-use OrderService, or None if configuration failed
        (in which case a friendly error has already been printed).
    """
    try:
        settings = get_settings()
    except ConfigError as exc:
        typer.secho("Configuration Error", fg=typer.colors.RED, bold=True)
        typer.echo(str(exc))
        return None

    logger = setup_logger(settings.log_file)
    logger.info("Application Started")

    try:
        client = BinanceFuturesClient(settings, logger)
    except BinanceAPIException as exc:
        logger.error("Binance API error during startup: %s", exc, exc_info=True)
        typer.secho("API Error", fg=typer.colors.RED, bold=True)
        typer.echo(friendly_api_message(exc))
        return None
    except BinanceRequestException as exc:
        logger.error("Binance request error during startup: %s", exc, exc_info=True)
        typer.secho("API Error", fg=typer.colors.RED, bold=True)
        typer.echo("The exchange rejected the startup request. Please try again.")
        return None
    except (ConnectionError, Timeout) as exc:
        logger.error("Network error during startup: %s", exc, exc_info=True)
        typer.secho("Network Error", fg=typer.colors.RED, bold=True)
        typer.echo("Could not reach Binance Testnet. Check your internet connection.")
        return None
    except Exception as exc:  # noqa: BLE001 - keep CLI output clean
        logger.error("Unexpected startup error: %s", exc, exc_info=True)
        typer.secho("Unexpected Error", fg=typer.colors.RED, bold=True)
        typer.echo("Something went wrong while starting the Binance client. See logs for details.")
        return None

    return OrderService(client, logger)


def _submit_order(symbol: str, side: str, order_type: str, quantity: float, price: Optional[float]) -> None:
    """Validate, display, submit, and print the result for one order."""
    try:
        validated = validate_order(
            symbol=symbol, side=side, order_type=order_type, quantity=quantity, price=price
        )
    except ValidationError as exc:
        _log_validation_failure(str(exc))
        typer.secho("Validation Error", fg=typer.colors.RED, bold=True)
        typer.echo(str(exc))
        raise typer.Exit(code=1)

    service = _build_order_service()
    if service is None:
        raise typer.Exit(code=1)

    _print_order_summary(
        validated.symbol, validated.side, validated.order_type, validated.quantity, validated.price
    )
    result = service.submit(validated)
    _print_result(result)


def _print_order_summary(symbol: str, side: str, order_type: str, quantity: float, price: Optional[float]) -> None:
    """Print the pre-submission order summary block."""
    typer.echo("=" * 35)
    typer.secho("TRADING ORDER SUMMARY", bold=True)
    typer.echo("=" * 35)
    typer.echo(f"Symbol:          {symbol}")
    typer.echo(f"Side:            {side}")
    typer.echo(f"Order Type:      {order_type}")
    typer.echo(f"Quantity:        {quantity}")
    if price is not None:
        typer.echo(f"Price:           {price}")
    typer.echo("=" * 35)


def _print_result(result: OrderResult) -> None:
    """Print the post-submission result block and set the exit code."""
    if result.success:
        typer.echo("BINANCE RESPONSE")
        typer.echo("=" * 35)
        typer.echo(f"Order ID:            {result.order_id}")
        typer.echo(f"Status:              {result.status}")
        typer.echo(f"Executed Quantity:   {result.executed_qty}")
        typer.echo(f"Average Price:       {result.avg_price}")
        typer.echo("=" * 35)
        typer.secho("Order Executed Successfully", fg=typer.colors.GREEN, bold=True)
    else:
        typer.secho(result.error_title or "Error", fg=typer.colors.RED, bold=True)
        typer.echo(result.error_detail or "The order could not be placed.")
        raise typer.Exit(code=1)


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    symbol: Optional[str] = typer.Option(None, "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: Optional[str] = typer.Option(None, "--side", help="BUY or SELL"),
    order_type: Optional[str] = typer.Option(None, "--type", "-t", help="MARKET or LIMIT"),
    quantity: Optional[float] = typer.Option(None, "--quantity", "-q", help="Order quantity"),
    price: Optional[float] = typer.Option(
        None, "--price", "-p", help="Limit price (required for LIMIT orders)"
    ),
) -> None:
    """Place an order directly or choose one of the subcommands."""
    if ctx.invoked_subcommand is not None:
        return

    provided = [symbol, side, order_type, quantity, price]
    if all(value is None for value in provided):
        typer.echo(ctx.get_help())
        raise typer.Exit()

    missing = []
    if symbol is None:
        missing.append("--symbol")
    if side is None:
        missing.append("--side")
    if order_type is None:
        missing.append("--type")
    if quantity is None:
        missing.append("--quantity")

    if missing:
        message = f"Missing required option(s): {', '.join(missing)}."
        _log_validation_failure(message)
        typer.secho("Validation Error", fg=typer.colors.RED, bold=True)
        typer.echo(message)
        raise typer.Exit(code=1)

    _submit_order(symbol, side, order_type, quantity, price)


@app.command()
def order(
    symbol: str = typer.Option(..., "--symbol", "-s", help="Trading pair, e.g. BTCUSDT"),
    side: str = typer.Option(..., "--side", help="BUY or SELL"),
    type: str = typer.Option(..., "--type", "-t", help="MARKET or LIMIT"),
    quantity: float = typer.Option(..., "--quantity", "-q", help="Order quantity"),
    price: Optional[float] = typer.Option(
        None, "--price", "-p", help="Limit price (required for LIMIT orders)"
    ),
) -> None:
    """Place an order using explicit CLI flags."""
    _submit_order(symbol, side, type, quantity, price)


@app.command()
def interactive() -> None:
    """Guided, beginner-friendly order placement via step-by-step prompts."""
    typer.secho("Binance Futures Testnet — Guided Order", bold=True)
    typer.echo("Answer the prompts below. Press Ctrl+C at any time to cancel.\n")

    symbol = typer.prompt("Trading pair (e.g. BTCUSDT)")
    side = typer.prompt("Side (BUY/SELL)")
    order_type = typer.prompt("Order type (MARKET/LIMIT)")
    quantity_raw = typer.prompt("Quantity")
    price_raw = None
    if order_type.strip().upper() == "LIMIT":
        price_raw = typer.prompt("Price")

    try:
        quantity = float(quantity_raw)
        price = float(price_raw) if price_raw is not None else None
    except ValueError:
        typer.secho("Validation Error", fg=typer.colors.RED, bold=True)
        typer.echo("Quantity and price must be numeric.")
        raise typer.Exit(code=1)

    try:
        validated = validate_order(
            symbol=symbol, side=side, order_type=order_type, quantity=quantity, price=price
        )
    except ValidationError as exc:
        _log_validation_failure(str(exc))
        typer.secho("Validation Error", fg=typer.colors.RED, bold=True)
        typer.echo(str(exc))
        raise typer.Exit(code=1)

    service = _build_order_service()
    if service is None:
        raise typer.Exit(code=1)

    typer.echo()
    _print_order_summary(
        validated.symbol, validated.side, validated.order_type, validated.quantity, validated.price
    )
    result = service.submit(validated)
    _print_result(result)


if __name__ == "__main__":
    app()
