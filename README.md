# Binance Futures Testnet Trading Bot

This is a small Python CLI application for placing test orders on the Binance
USDT-M Futures Testnet. It supports BUY and SELL orders, both MARKET and LIMIT,
with clean input validation, logging, and readable terminal output.

The project is intentionally simple and interview-friendly. The Binance API code
is kept separate from the CLI layer, credentials are loaded from `.env`, and all
important requests, responses, and errors are written to a log file.

## What This Project Does

- Places MARKET orders on Binance Futures Testnet
- Places LIMIT orders on Binance Futures Testnet
- Supports both BUY and SELL sides
- Accepts inputs from the command line
- Validates inputs before calling Binance
- Prints a clear order summary and response
- Logs API requests, responses, validation failures, and exceptions
- Handles common API and network errors without showing stack traces to users
- Includes an optional interactive mode for beginners

## Project Structure

```text
trading_bot/
  bot/
    __init__.py
    client.py             Binance Futures client wrapper
    orders.py             Order submission and error handling
    validators.py         CLI input validation
    logging_config.py     File logging setup
    config.py             .env loading and settings
    cli.py                Typer CLI commands
  logs/
    trading.log           Runtime logs
  .env.example            Example environment file
  .gitignore
  main.py                 CLI entry point
  README.md
  requirements.txt
```

There is also a convenience `main.py` one folder above this project so the app
can be run from `C:\Users\nagar\Downloads\trading_bot`.

## Requirements

- Python 3.12 or any compatible Python 3.x version
- Binance Futures Testnet account
- Binance Futures Testnet API key and secret

Install dependencies:

```powershell
pip install -r requirements.txt
```

If you are using the included virtual environment:

```powershell
venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Setup

1. Open Binance Futures Testnet:

```text
https://testnet.binancefuture.com
```

2. Log in and create an API key.

3. Copy `.env.example` to `.env`.

4. Add your real Futures Testnet credentials:

```env
BINANCE_API_KEY=your_futures_testnet_api_key
BINANCE_API_SECRET=your_futures_testnet_api_secret
```

Do not use real Binance live trading keys. This project is only for the Binance
Futures Testnet.

## How To Run

From the outer folder:

```powershell
cd C:\Users\nagar\Downloads\trading_bot
```

Show help:

```powershell
python main.py --help
```

Place a MARKET BUY order:

```powershell
python main.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

Place a MARKET SELL order:

```powershell
python main.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.01
```

Place a LIMIT BUY order:

```powershell
python main.py --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.01 --price 65000
```

Place a LIMIT SELL order:

```powershell
python main.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 67000
```

You can also use the subcommand style:

```powershell
python main.py order --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

Interactive mode:

```powershell
python main.py interactive
```

## Example Output

```text
===================================
TRADING ORDER SUMMARY
===================================
Symbol:          BTCUSDT
Side:            BUY
Order Type:      MARKET
Quantity:        0.01
===================================
BINANCE RESPONSE
===================================
Order ID:            19338571171
Status:              NEW
Executed Quantity:   0.0000
Average Price:       None
===================================
Order Executed Successfully
```

For LIMIT orders, Binance may return status `NEW`. That usually means the order
was accepted and is waiting in open orders until the market reaches the limit
price.

## Logs

All logs are written here:

```text
logs/trading.log
```

The log file includes:

- Application start
- Binance server time sync
- API request details
- API response details
- Order success
- API errors
- Network errors
- Validation failures
- Unexpected exceptions

Example successful MARKET order log:

```text
INFO Sending BUY MARKET order for BTCUSDT (qty=0.01)
INFO Received response for BTCUSDT MARKET order: {'orderId': 19338571171, ...}
INFO Order Success
```

## Test Results

The project was run against Binance Futures Testnet.

Successful test:

```text
MARKET BUY BTCUSDT quantity 0.01
Result: Order accepted successfully
Order ID: 19338571171
Status: NEW
```

Validation test:

```text
Command: python main.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0
Result: Validation Error - Quantity must be greater than 0.
```

LIMIT order test notes:

- A BUY LIMIT order with price `100000` was rejected because the price was too
  high for the current Binance Futures Testnet price range.
- Use a BUY LIMIT price below the current market price, for example `65000`.
- Use a SELL LIMIT price above the current market price, for example `67000`.
- If Binance Testnet returns a temporary `502 Bad Gateway`, the app retries and
  then shows a clean message if Binance is still unavailable.

## Troubleshooting

| Problem | Meaning | Fix |
| --- | --- | --- |
| `Configuration Error` | `.env` is missing or credentials are empty | Fill `BINANCE_API_KEY` and `BINANCE_API_SECRET` |
| `Invalid API Key format` | The key is not a valid testnet key | Generate a new Futures Testnet key |
| `Signature for this request is not valid` | API secret does not match the API key | Copy the correct secret from the same key pair |
| `Timestamp ahead of server time` | Local time and Binance time differ | The app now syncs Binance server time automatically |
| `Limit price can't be higher...` | Limit price violates Binance price rules | Use a valid price near current market |
| `Binance Futures Testnet is temporarily unavailable` | Binance returned a temporary server/gateway error | Wait and retry |
| `Network Error` | Internet or Binance endpoint could not be reached | Check connection and retry |

## Assumptions

- This bot is for Binance Futures Testnet only.
- It is not meant for live trading.
- MARKET orders may return `NEW` on testnet depending on Binance testnet
  matching behavior.
- LIMIT orders can remain open until the market reaches the selected price.

## Future Improvements

- Add order history and open order lookup commands
- Add cancel order command
- Add Stop-Limit order support
- Add tests with a mocked Binance client
- Add cleaner table output for order responses
