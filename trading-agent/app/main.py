from __future__ import annotations

import os
import base64
import gzip
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

from .config import Settings
from .emailer import send_email
from .global_news import fetch_global_news
from .market_calendar import is_in_scheduled_report_window
from .market_data import get_daily_bars, get_latest_quotes
from .news import fetch_latest_news
from .portfolio import OPPORTUNITY_UNIVERSE
from .report import render_html_report, render_intelligence_report
from .signals import analyze
from .trade_plan import build_trade_plans


NEW_YORK = ZoneInfo("America/New_York")


def _importance_from_company_news(item: dict[str, object]) -> str:
    if item.get("risk_level") == "HIGH":
        return "HIGH"
    if item.get("sentiment") == "NEGATIVE" or abs(int(item.get("keyword_score", 0))) >= 2:
        return "MEDIUM"
    return "LOW"


def _enrich_company_news(items: list[dict[str, object]]) -> list[dict[str, object]]:
    enriched: list[dict[str, object]] = []
    for item in items:
        symbols = [str(s).upper() for s in item.get("symbols", [])]
        headline = str(item.get("headline", ""))
        summary = str(item.get("summary", "") or "")
        enriched.append({
            **item,
            "importance": _importance_from_company_news(item),
            "region": "Company / portfolio",
            "category": "Corporate developments",
            "what_happened": summary[:700] if summary else headline,
            "why_happened": (
                summary[:700] if summary
                else "The connected news feed did not provide a substantive summary; open the original source for the cause and context."
            ),
            "why_it_matters": (
                f"This is company-specific information associated with {', '.join(symbols) or 'the monitored market'}. "
                "Verify whether it changes the company's earnings outlook, competitive position, cash needs or regulatory exposure."
            ),
            "market_impact": (
                "Potential company or sector impact. The direction and magnitude cannot be established from headline sentiment alone."
            ),
            "portfolio_impact": (
                f"Potentially relevant to tracked ticker(s): {', '.join(symbols)}. "
                "No personal position P&L is calculated without share quantities and cost bases."
            ),
            "source_type": "Alpaca News",
        })
    return enriched


def _combine_news(
    global_items: list[dict[str, object]],
    company_items: list[dict[str, object]],
) -> list[dict[str, object]]:
    seen: set[str] = set()
    unique: list[dict[str, object]] = []
    for item in global_items + company_items:
        url = str(item.get("url") or "")
        headline = str(item.get("headline") or "")
        key = url or headline.lower()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(item)
    priority = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    unique.sort(key=lambda item: str(item.get("created_at", "")), reverse=True)
    unique.sort(key=lambda item: priority.get(str(item.get("importance", "MEDIUM")), 2))
    return unique[:10]


def main() -> None:
    settings = Settings.from_env()

    event_name = os.getenv("GITHUB_EVENT_NAME", "")
    test_email_mode = (
        event_name == "push" and os.getenv("TEST_EMAIL_MODE", "").lower() == "true"
    )
    # A one-time visual test sends the exact Chinese two-template proof only.
    # It does not query market data, claim a market close, or change the live report path.
    if test_email_mode:
        if not all((settings.resend_api_key, settings.email_to, settings.email_from)):
            raise RuntimeError("Email configuration is incomplete for the one-time visual test.")
        encoded_path = Path(__file__).resolve().parents[1] / "email-templates" / "chinese-visual-preview.html.gz.b64"
        html_body = gzip.decompress(base64.b64decode(encoded_path.read_text(encoding="utf-8"))).decode("utf-8")
        now = datetime.now(NEW_YORK)
        body = (
            "你好！\n\n"
            "这是一封单次中文版邮件视觉测试。邮件中包含你确认的两套内容样稿："
            "美股盘前全球投资情报，以及美股盘后全球投资研究报告。\n\n"
            "所有“待接入 / 待计算 / 占位符”均为设计样稿，不代表当前真实行情。"
            "本邮件不是今日盘前或盘后实际研究报告。\n\n"
            "PERSONAL INVESTMENT INTELLIGENCE\n"
            "全球市场 · 个人投资组合 · 投资决策\n"
        )
        subject = "【测试邮件】PERSONAL INVESTMENT INTELLIGENCE｜中文版双邮件视觉预览"
        idempotency_key = f"investment-os:{now.strftime('%Y-%m-%d')}:chinese-visual-preview:test"
        response = send_email(
            api_key=settings.resend_api_key,
            sender=settings.email_from,
            recipient=settings.email_to,
            subject=subject,
            body=body,
            html_body=html_body,
            idempotency_key=idempotency_key,
        )
        print(f"Chinese visual preview test submitted to Resend. Email ID: {response.get('id', 'unavailable')}")
        print(f"Idempotency key: {idempotency_key}")
        return

    settings.validate_market_data()

    # Scheduled market runs are the normal path. Ordinary pushes/manual runs cannot send.
    if event_name != "schedule":
        print("Non-scheduled run: tests or manual verification only; no email will be sent.")
        return

    report_mode = os.getenv("REPORT_MODE", "POST_MARKET").upper()
    if not test_email_mode:
        allowed, reason = is_in_scheduled_report_window(report_mode)
        if not allowed:
            print(f"Report skipped: {reason}")
            return

    market_now = datetime.now(NEW_YORK)
    report_date = market_now.strftime("%Y-%m-%d")

    bars = get_daily_bars(
        settings.alpaca_key,
        settings.alpaca_secret,
        settings.watchlist,
        lookback_days=1095,
    )

    quotes: dict[str, dict[str, object]] = {}
    quote_error: str | None = None
    try:
        quotes = get_latest_quotes(settings.alpaca_key, settings.alpaca_secret, settings.watchlist)
    except Exception as exc:
        quote_error = type(exc).__name__

    analyses_list = [
        analyze(symbol, bars[symbol])
        for symbol in settings.watchlist
        if symbol in bars
    ]
    present = {str(item.get("symbol")) for item in analyses_list}
    for symbol in settings.watchlist:
        if symbol not in present:
            analyses_list.append({
                "symbol": symbol,
                "signal": "INSUFFICIENT_DATA",
                "notes": ["No daily bars returned by the connected market-data feed."],
            })

    news_errors: list[str] = []
    global_items: list[dict[str, object]] = []
    company_items: list[dict[str, object]] = []
    try:
        global_items = fetch_global_news(
            lookback_hours=18 if report_mode == "PRE_MARKET" else 24,
            limit=50,
        )
    except Exception as exc:
        news_errors.append(f"GDELT ({type(exc).__name__})")

    try:
        company_raw = fetch_latest_news(
            settings.alpaca_key,
            settings.alpaca_secret,
            settings.watchlist,
            lookback_hours=18 if report_mode == "PRE_MARKET" else 24,
            limit=50,
        )
        company_items = _enrich_company_news(company_raw)
    except Exception as exc:
        news_errors.append(f"Alpaca News ({type(exc).__name__})")

    news = _combine_news(global_items, company_items)
    opportunity_results = [
        item for item in analyses_list
        if str(item.get("symbol")) in OPPORTUNITY_UNIVERSE
    ]
    trade_plans = build_trade_plans(
        opportunity_results,
        news,
        daily_risk_budget_usd=settings.risk_budget_usd,
        max_position_value_usd=settings.max_position_value_usd,
        max_positions=5,
    )

    report = render_intelligence_report(
        report_mode=report_mode,
        bars=bars,
        quotes=quotes,
        analyses_list=analyses_list,
        news=news,
        trade_plans=trade_plans,
        news_errors=news_errors + ([f"Latest IEX quotes ({quote_error})"] if quote_error else []),
        trading_capital_chf=settings.trading_capital_chf,
    )
    html_report = render_html_report(report, report_mode=report_mode)

    label = "PRE-MARKET" if report_mode == "PRE_MARKET" else "POST-MARKET"
    test_marker = "[TEST] " if test_email_mode else ""
    subject = f"{test_marker}[{label}] Global Investment Intelligence | {market_now.strftime('%d %b %Y')}"
    run_kind = "test" if test_email_mode else "scheduled"
    idempotency_key = f"investment-os:{report_date}:{report_mode.lower()}:{run_kind}"

    response = send_email(
        api_key=settings.resend_api_key,
        sender=settings.email_from,
        recipient=settings.email_to,
        subject=subject,
        body=report,
        html_body=html_report,
        idempotency_key=idempotency_key,
    )
    print(f"{test_marker}{label} report submitted to Resend. Email ID: {response.get('id', 'unavailable')}")
    print(f"Idempotency key: {idempotency_key}")


if __name__ == "__main__":
    main()
