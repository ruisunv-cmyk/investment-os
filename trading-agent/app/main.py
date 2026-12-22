from __future__ import annotations

import os
from datetime import datetime
from zoneinfo import ZoneInfo
from pandas import DataFrame

from .backtesting import run_backtest
from .config import Settings
from .emailer import send_email
from .market_data import get_daily_bars
from .market_calendar import is_nyse_trading_day
from .news import fetch_latest_news
from .report import render_html_report, render_report
from .signals import analyze
from .trade_plan import build_trade_plans


def main() -> None:
    settings = Settings.from_env()
    settings.validate_market_data()

    report_mode = os.getenv("REPORT_MODE", "POST_MARKET").upper()
    if report_mode not in {"PRE_MARKET", "POST_MARKET"}:
        raise ValueError("REPORT_MODE must be PRE_MARKET or POST_MARKET.")

    market_date = datetime.now(ZoneInfo("America/New_York")).date()
    if not is_nyse_trading_day(market_date):
        print(f"{market_date}: NYSE is closed today; briefing email skipped.")
        return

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
            lookback_hours=18 if report_mode == "PRE_MARKET" else 24,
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
    report = render_report(
        results,
        backtests,
        news,
        trade_plans,
        news_error,
        daily_risk_budget_usd=settings.risk_budget_usd,
        max_position_value_usd=settings.max_position_value_usd,
        report_mode=report_mode,
    )
    html_report = render_html_report(report, report_mode=report_mode)
    print(report)

    if settings.resend_api_key and settings.email_to and settings.email_from:
        label = "盘前" if report_mode == "PRE_MARKET" else "盘后"
        send_email(
            settings.resend_api_key,
            settings.email_from,
            settings.email_to,
            f"Investment OS｜美股{label}投资简报",
            report,
            html_report,
        )


if __name__ == "__main__":
    main()
