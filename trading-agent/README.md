# US Trading Agent (Advisory Only)

Python market research engine alongside Investment OS.

## Safety
- Advisory only: no order placement, modification, or cancellation.
- No brokerage trading credentials or trading endpoints.
- Never commit API keys, portfolio data, email addresses, or trade logs.
- Signals are observations, not forecasts or guarantees.

## MVP
- Alpaca daily market bars using IEX feed.
- RSI, MACD, EMA and ATR indicators.
- Transparent rule-based watchlist analysis.
- Risk-budget position sizing calculation (not an order).
- Optional daily email through Resend.
- GitHub Actions schedule and unit tests.

## Setup
Python 3.11+. From this directory:

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
python -m app.main
```

Set `ALPACA_API_KEY_ID`, `ALPACA_API_SECRET_KEY`, `RESEND_API_KEY`, `EMAIL_TO`, and `EMAIL_FROM` in local environment or GitHub Actions secrets. Never send credentials in chat or commit them.

Alpaca Basic/IEX is not a consolidated all-exchange feed. Check data coverage and timestamps before relying on results. Scheduled runs are low-frequency; verify provider plans and actual costs against the USD 20/month budget.

Run tests: `python -m unittest discover -s tests -v`.


## CI verification
The GitHub Actions workflow runs the Python unit tests whenever this directory changes. With all five repository secrets configured, the same workflow also performs the live market-data retrieval and sends the email report.
