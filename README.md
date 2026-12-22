# Investment OS — Personal Investment Intelligence

**GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.**

Investment OS combines the existing Next.js dashboard with a separate Python research engine. The research engine is advisory-only and is designed to send exactly two consolidated email reports on each NYSE trading day:

- **Pre-market intelligence:** around 90 minutes before the regular US session opens.
- **Post-market intelligence:** 30–60 minutes after the official NYSE close, including early-close days.

Code pushes and manual workflow runs execute tests only. They do not send emails. Scheduled runs are the only permitted email trigger. Resend idempotency keys reduce duplicate delivery on same-day retries of the same report type.

## Personal portfolio profile

The six long-term holdings are configured in `trading-agent/app/portfolio.py`:

- HSAI — Hesai Group
- RR.L — Rolls-Royce Holdings
- TME — Tencent Music Entertainment
- BBAI — BigBear.ai
- RXRX — Recursion Pharmaceuticals
- NIO — NIO Inc.

The separate short-term trading account is CHF 1,000, balanced, cash-only, with no leverage, no margin and no automated execution. Personal holdings P&L is not calculated until quantities and cost bases are available.

## Email report content

The pre-market report covers the global market snapshot, prioritised news, economic-calendar status, corporate announcements, all six holdings, a curated US opportunity scanner and a daily strategy summary.

The post-market report covers US market proxies, major movers in the curated universe, new global developments, all six holdings, institutional-data availability, short-term research review, next-session scenarios and one beginner-friendly financial concept.

The email is delivered as responsive HTML with a plain-text alternative.

## Connected data and limitations

Currently connected:
- Alpaca IEX US equity daily bars and latest quotes.
- Alpaca company/news feed.
- GDELT global headline discovery with source links and publication timestamps.
- NYSE calendar for holidays and early-close sessions.
- Resend email delivery.

Not connected yet:
- Official economic-calendar consensus/actual values.
- VIX and index futures.
- Spot FX, commodities and official Treasury yields.
- London Stock Exchange quotes for RR.L.
- Verified company financial statements, earnings calendars, analyst ratings and price targets.
- SEC institutional ownership and insider transactions, short interest and options flow.
- Full-market US equity screening; the current scanner uses a curated liquid watchlist.

Unavailable data is labelled as unavailable rather than fabricated. IEX is one exchange feed, not the consolidated SIP feed. GDELT headlines are discovery leads; open source articles for context.

## GitHub Actions schedule

All schedules use `America/New_York`:
- 08:00 ET — pre-market.
- 13:45 ET — early-close post-market check; skipped on normal sessions.
- 16:30 ET — regular-close post-market check; skipped on early-close sessions.

The application also checks the official NYSE calendar and valid delivery window before sending.

## Repository secrets

Existing secrets are sufficient for the current integrations:

- `ALPACA_API_KEY_ID`
- `ALPACA_API_SECRET_KEY`
- `RESEND_API_KEY`
- `EMAIL_TO`
- `EMAIL_FROM`

No new API key is required for the GDELT headline-discovery integration.

## Development

Web application: Next.js 15 / React 19 under `src/`.

Python research engine:

```bash
cd trading-agent
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

## Safety

- No brokerage order endpoints or trading execution code.
- No forced BUY/SELL labels when evidence is insufficient.
- Long-term portfolio research is separate from the short-term CHF account.
- No position size or personal P&L is invented.
- No individual stock-alert or breaking-news emails.
