# Investment OS

Investment OS is a Next.js application with a separate Python research engine for US equities.

## Components

- **Web application:** Next.js 15 / React 19 under `src/`.
- **US Trading Agent:** Python advisory-only market research engine under `trading-agent/`.
- **Scheduled research:** GitHub Actions workflow at `.github/workflows/daily-research.yml`.

## Trading Agent

The agent retrieves daily bars from Alpaca's IEX feed, calculates technical indicators, produces transparent rule-based observations, and can email a daily report through Resend.

It is strictly **advisory only**. There is no order-placement, order-modification, or order-cancellation code.

See [trading-agent/README.md](trading-agent/README.md) for setup and required environment variables.

## Secrets

Configure these as GitHub Actions repository secrets before enabling live scheduled runs:

- `ALPACA_API_KEY_ID`
- `ALPACA_API_SECRET_KEY`
- `RESEND_API_KEY`
- `EMAIL_TO`
- `EMAIL_FROM`

Do not commit real credentials, personal portfolio data, or private trading logs.

## Development

For the web app, use the package scripts in `package.json`.

For the Python agent:

```bash
cd trading-agent
pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m app.main
```
