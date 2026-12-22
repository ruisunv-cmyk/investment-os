from .config import Settings
from .emailer import send_email
from .market_data import get_daily_bars
from .report import render_report
from .signals import analyze


def main() -> None:
    settings = Settings.from_env()
    settings.validate_market_data()
    bars = get_daily_bars(settings.alpaca_key, settings.alpaca_secret, settings.watchlist)
    results = [analyze(symbol, frame) for symbol, frame in bars.items()]
    report = render_report(results)
    print(report)
    if settings.resend_api_key and settings.email_to and settings.email_from:
        send_email(settings.resend_api_key, settings.email_from, settings.email_to,
                   "US Trading Agent — Daily Research", report)


if __name__ == "__main__":
    main()
