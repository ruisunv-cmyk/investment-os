from __future__ import annotations

from pandas import DataFrame

from .backtesting import run_backtest
from .config import Settings
from .emailer import send_email
from .market_data import get_daily_bars
from .news import fetch_latest_news
from .report import render_report
from .signals import analyze
from .trade_plan import build_trade_plans


def main() -> None:
    settings = Settings.from_env()
    settings.validate_market_data()

    bars = get_daily_bars(
        settings.alpaca_key,
        settings.alpaca_secret,
        settings.watchlist,
        lookback_days=1095,
    )
    results = [
        analyze(symbol, bars.get(symbol, DataFrame()))
        for symbol in settings.watchlist
    ]
    backtests = {
        symbol: run_backtest(frame)
        for symbol, frame in bars.items()
    }

    news: list[dict[str, object]] = []
    news_error: str | None = None
    try:
        news = fetch_latest_news(
            settings.alpaca_key,
            settings.alpaca_secret,
            settings.watchlist,
            lookback_hours=24,
            limit=50,
        )
    except Exception as exc:
        # Do not log request payloads or credentials; preserve the rest of the report.
        news_error = type(exc).__name__

    trade_plans = build_trade_plans(
        results,
        news,
        daily_risk_budget_usd=settings.risk_budget_usd,
        max_position_value_usd=settings.max_position_value_usd,
        max_positions=2,
    )
    report = render_report(results, backtests, news, trade_plans, news_error)
    print(report)

    if settings.resend_api_key and settings.email_to and settings.email_from:
        send_email(
            settings.resend_api_key,
            settings.email_from,
            settings.email_to,
            "Investment OS — US Daily Research & Trade Plan",
            report,
        )


if __name__ == "__main__":
    main()
