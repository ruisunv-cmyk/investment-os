# US Trading Agent (Advisory Only)

Python market research engine alongside Investment OS.

## Email schedule
On NYSE trading days, the agent sends two reports (New York time):
- **08:45 ET — Pre-market:** 45 minutes before the regular session. Uses the most recent completed daily candle and an 18-hour news window. It does not contain live pre-market quotes or futures.
- **16:30 ET — Post-market:** 30 minutes after the regular session close. Uses the most recent completed daily candle and a 24-hour news window.

The IANA timezone `America/New_York` keeps these times aligned through daylight-saving changes. Weekends and NYSE holidays are skipped. Repository code pushes run tests only and do not send emails. Manual workflow dispatch sends a post-market edition.

## Email format
Resend sends both:
- A responsive HTML edition with section cards, signal badges, news links and readable tables.
- A plain-text fallback for email clients that do not display HTML.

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
- NYSE trading calendar to avoid stale holiday reports.
- GitHub Actions scheduled execution and unit tests.

## Important interpretation limits
- Alpaca Basic/IEX is not a consolidated all-exchange feed.
- The pre-market email does not include live pre-market quote data or futures.
- The news classifier is a keyword heuristic, not a trained financial NLP model or editorial verification.
- Backtests are in-sample historical simulations. They exclude taxes, commissions and several market microstructure effects, and do not establish future profitability.
- Corporate-action adjustment is requested from Alpaca and the engine blocks large detected price discontinuities, but data should still be checked before interpreting a strategy result.
- The market calendar package ships calendar rules locally; update dependencies periodically for holiday-calendar corrections.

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
