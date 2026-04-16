# Binance Futures Testnet Trading Bot

A small Python CLI application for placing `MARKET` and `LIMIT` orders on Binance USD-M Futures Testnet with input validation, reusable structure, logging, and clear terminal output.

## Features

- Place `MARKET` and `LIMIT` orders
- Support both `BUY` and `SELL`
- Validate CLI input before sending requests
- Separate API client, order logic, validators, and CLI entry point
- Log request flow, responses, and errors to file
- Dry-run mode for local verification without real API credentials
- Exchange-backed safe test mode using Binance's `/fapi/v1/order/test`
- Automatic server time sync retry when Binance rejects a request for timestamp drift

## Project Structure

```text
.
|-- bot
|   |-- __init__.py
|   |-- client.py
|   |-- exceptions.py
|   |-- logging_config.py
|   |-- orders.py
|   `-- validators.py
|-- logs
|   |-- limit_order.log
|   `-- market_order.log
|-- cli.py
|-- README.md
`-- requirements.txt
```

## Requirements

- Python 3.10+
- Binance Futures Testnet API key and secret for real order placement

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Set credentials as environment variables for real testnet orders:

```powershell
$env:BINANCE_API_KEY="your_api_key"
$env:BINANCE_API_SECRET="your_api_secret"
```

## Usage

### MARKET order

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001
```

### LIMIT order

```bash
python cli.py --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.001 --price 70000
```

### Safe exchange validation without placing a live order

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001 --exchange-test
python cli.py --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.001 --price 70000 --exchange-test
```

### Custom log file

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001 --log-file logs/my_market_run.log
```

### Dry-run example

```bash
python cli.py --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001 --dry-run --log-file logs/market_order.log
python cli.py --symbol BTCUSDT --side SELL --order-type LIMIT --quantity 0.001 --price 70000 --dry-run --log-file logs/limit_order.log
```

## CLI Arguments

- `--symbol` Required trading pair, for example `BTCUSDT`
- `--side` Required `BUY` or `SELL`
- `--order-type` Required `MARKET` or `LIMIT`
- `--quantity` Required positive decimal quantity
- `--price` Required for `LIMIT`, must not be supplied for `MARKET`
- `--api-key` Optional, defaults to `BINANCE_API_KEY`
- `--api-secret` Optional, defaults to `BINANCE_API_SECRET`
- `--base-url` Optional, defaults to `https://demo-fapi.binance.com`
- `--exchange-test` Ask Binance to validate the order without sending it to the matching engine
- `--log-file` Optional path to the log output
- `--timeout` Optional HTTP timeout in seconds
- `--recv-window` Optional Binance `recvWindow`
- `--dry-run` Skip the real API call and emit a mock success response

## Output

The CLI prints:

- Order request summary
- Order response details with `orderId`, `status`, `executedQty`, and `avgPrice` when available
- A final success or failure message

## Logging

Logs are written to the file passed via `--log-file`. For real API calls, the file includes:

- CLI request summary
- API request metadata
- API response payload summary
- Errors and stack traces when failures occur

Two real testnet execution logs are included in [`logs`](./logs):

- [`logs/market_order.log`](./logs/market_order.log)
- [`logs/limit_order.log`](./logs/limit_order.log)

## Assumptions

- As of April 15, 2026, Binance's current USD-M Futures docs list `https://demo-fapi.binance.com` as the testnet REST base URL, so that is the default used by this project.
- The assignment text used `https://testnet.binancefuture.com`. If you want to use that older host, you can still override it with `--base-url` or `BINANCE_BASE_URL`.
- The included `market_order.log` and `limit_order.log` were generated from successful live Binance Futures Testnet orders on April 15, 2026.
- Dry-run mode still exists for local validation when credentials are unavailable.
- Spot Demo Mode documentation was also reviewed, but this project intentionally uses the Derivatives USD-M Futures API because the task is for Binance Futures Testnet.

## Error Handling

The app handles:

- Invalid CLI input
- Missing API credentials
- Binance API errors
- Network/request failures
- Unexpected runtime failures

## Notes

- `MARKET` orders request `newOrderRespType=RESULT` so filled order details are returned when available.
- For responses where average price is not immediately available, the bot attempts to query the order and enrich the output.
- If Binance rejects a signed request with timestamp drift, the client syncs with `/fapi/v1/time` and retries once automatically.
- If you want to test request validity without creating a real order, use `--exchange-test`, which maps to Binance's documented `POST /fapi/v1/order/test` endpoint.

## Documentation References

- Spot demo mode general info: <https://developers.binance.com/docs/binance-spot-api-docs/demo-mode/general-info>
- Binance derivatives docs home: <https://developers.binance.com/docs/derivatives/>
- USD-M Futures general info: <https://developers.binance.com/docs/derivatives/usds-margined-futures/general-info>
- USD-M Futures new order: <https://developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/New-Order>
- USD-M Futures test new order: <https://developers.binance.com/docs/derivatives/usds-margined-futures/trade/rest-api/New-Order-Test>
