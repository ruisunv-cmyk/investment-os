# US Trading Agent (Advisory Only)

Python market research engine alongside Investment OS.

## Safety
- Advisory only: no order placement, modification, or cancellation.
- No brokerage trading credentials or trading endpoints.
- Never commit API keys, portfolio data, email addresses, or trade logs.
- Signals are observations, not forecasts or guarantees.

## Features
- Alpaca daily market bars from the IEX feed, requesting split/dividend-adjusted history.
- RSI, MACD, EMA and ATR indicators with beginner-friendly Chinese explanations.
- Rule-based trend observations; no signal is treated as an order.
- Historical long-only backtest with next-session execution, conservative stop-first handling, slippage, data-quality checks and a same-window buy-and-hold benchmark.
- Alpaca news feed with transparent keyword-based sentiment and event-risk flags.
- Conditional long-only trade plans with daily risk-budget and per-position notional caps.
- Chinese daily email report through Resend.
- GitHub Actions scheduled execution and unit tests.

## Important interpretation limits
- Alpaca Basic/IEX is not a consolidated all-exchange feed.
- The news classifier is a keyword heuristic, not a trained financial NLP model or editorial verification.
- Backtests are in-sample historical simulations. They exclude taxes, commissions and several market microstructure effects, and do not establish future profitability.
- Corporate-action adjustment is requested from Alpaca and the engine blocks large detected price discontinuities, but data should still be checked before interpreting a strategy result.
- This agent is strictly advisory-only.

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

Run tests:

```bash
python -m unittest discover -s tests -v
```
