# Personal Investment Intelligence

**Global markets. Your portfolio. Better decisions.**

An advisory-only research desk that delivers exactly two consolidated email reports on each NYSE trading day:

- **Pre-market:** 90 minutes before the regular US open.
- **Post-market:** 30–60 minutes after the official close, including early-close sessions.

Code pushes and manual workflow runs execute tests only. Only scheduled market-session runs can send email. Resend idempotency keys are used to make same-day retries of the same report type safe.

## Current portfolio configuration

The six tracked holdings are configured in `app/portfolio.py`:

- HSAI — Hesai Group
- RR.L — Rolls-Royce Holdings (London)
- TME — Tencent Music Entertainment
- BBAI — BigBear.ai
- RXRX — Recursion Pharmaceuticals
- NIO — NIO Inc.

The short-term account is separate: CHF 1,000, balanced, cash-only, no leverage, no margin and no automated execution. Position quantities and cost bases have not been provided, so the system never invents personal P&L.

## Current connected data

- Alpaca IEX daily US equity bars and latest quotes (coverage is IEX, not the full SIP consolidated tape).
- Alpaca company/news feed for the configured US research universe.
- GDELT global headline discovery (source links and timestamps included).
- NYSE trading calendar, including holidays and early closes.
- Resend HTML + plain-text email with a stable idempotency key.

## Clearly identified gaps

The following need a dedicated, verified data source before they can be populated: official economic-event calendar with consensus/actual values; FRED macro series; VIX and index futures; spot FX and commodities; London Stock Exchange quotes for RR.L; verified company financial statements and earnings calendar; analyst rating/target changes; institutional ownership, insider transactions, short interest and options flow. Until connected, reports label these items unavailable rather than fabricate figures.

The opportunity scanner is currently a curated liquid watchlist, not a scan of every US-listed company. Fundamental and technical conclusions are presented separately.

## Email schedule

GitHub Actions uses `America/New_York`:
- 08:00 ET — pre-market, around 90 minutes before the 09:30 open.
- 13:45 ET — post-market for 13:00 early-close sessions (the code checks the official NYSE close and skips this run on normal days).
- 16:30 ET — post-market for regular 16:00 close sessions (the code skips this on early-close days).

The application independently checks the official NYSE calendar and send window. Weekends, market holidays and wrong-session triggers are skipped.

## Secrets

Existing secrets remain unchanged:
- `ALPACA_API_KEY_ID`
- `ALPACA_API_SECRET_KEY`
- `RESEND_API_KEY`
- `EMAIL_TO`
- `EMAIL_FROM`

No additional API keys are required for the current GDELT headline-discovery integration. All other unavailable data services are disclosed in the report.

## Run tests

```bash
cd trading-agent
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Safety

- Advisory only: no brokerage trading endpoints or order execution code.
- No forced BUY/SELL recommendations.
- No separate stock alerts or breaking-news emails.
- No email on code push or manual workflow run.
- Market facts must carry a source and timestamp where available.
