from __future__ import annotations

from datetime import datetime, timezone


def render_report(
    results: list[dict[str, object]],
    backtests: dict[str, dict[str, object]] | None = None,
    news: list[dict[str, object]] | None = None,
    trade_plans: list[dict[str, object]] | None = None,
    news_error: str | None = None,
) -> str:
    backtests = backtests or {}
    news = news or []
    trade_plans = trade_plans or []

    lines = [
        "US MARKET DAILY RESEARCH & CONDITIONAL TRADE PLAN",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "ADVISORY ONLY — no orders are placed, modified, or cancelled.",
        "Signals and keyword news scores are research aids, not forecasts or guarantees.",
        "Market data uses Alpaca IEX and may not match a consolidated all-exchange feed.",
        "Historical bars request split/dividend adjustment; the backtest also blocks detected extreme price discontinuities.",
        "",
        "1) TECHNICAL WATCHLIST",
    ]

    for item in results:
        lines.append(f"{item['symbol']}: {item['signal']}")
        lines.extend(f"  - {note}" for note in item.get("notes", []))
        lines.append("")

    lines.append("2) HISTORICAL STRATEGY BACKTEST")
    lines.append("Long-only EMA20/EMA50 + MACD + RSI setup; prior-close signal, next-session open execution.")
    lines.append("Uses ATR stop/target, 5 bps adverse slippage per side; excludes taxes and commissions.")
    if not backtests:
        lines.append("No backtest results are available.")
    for symbol, metrics in backtests.items():
        if metrics.get("status") != "OK":
            lines.append(f"{symbol}: {metrics.get('status')} — {metrics.get('note', 'No performance metrics available.')}")
            continue
        pf = metrics.get("profit_factor")
        pf_text = str(pf) if pf is not None else "n/a"
        lines.append(
            f"{symbol} ({metrics.get('start_date')} to {metrics.get('end_date')}, {metrics.get('bar_count')} bars): "
            f"trades={metrics['trade_count']}; win rate={float(metrics['win_rate_pct']):.1f}%; "
            f"profit factor={pf_text}; strategy return={float(metrics['total_return_pct']):.2f}%; "
            f"20% buy-and-hold benchmark={float(metrics['benchmark_return_pct']):.2f}%; "
            f"max drawdown={float(metrics['max_drawdown_pct']):.2f}%; "
            f"average trade={float(metrics['average_trade_pct']):.2f}%."
        )
    lines.append("Backtest results are historical and in-sample; they do not establish future profitability.")
    lines.append("If a symbol shows DATA_QUALITY_WARNING, do not interpret its backtest until the price series is reviewed.")
    lines.append("")

    lines.append("3) NEWS & EVENT RISK (last 24 hours)")
    if news_error:
        lines.append(f"News feed unavailable: {news_error}")
    elif not news:
        lines.append("No matching news articles returned for the watchlist.")
    else:
        for article in news[:10]:
            symbols = ",".join(str(s) for s in article.get("symbols", []))
            stamp = article.get("created_at", "")
            lines.append(
                f"[{article.get('risk_level')}/{article.get('sentiment')}] "
                f"{symbols} | {article.get('headline')} | {article.get('source')} | {stamp}"
            )
            risk_terms = article.get("risk_terms", [])
            if risk_terms:
                lines.append("  - High-risk keywords: " + ", ".join(str(t) for t in risk_terms))
            if article.get("url"):
                lines.append("  - " + str(article["url"]))
        lines.append("News sentiment is a transparent keyword heuristic, not a trained financial NLP model.")
    lines.append("")

    lines.append("4) CONDITIONAL LONG-ONLY TRADE PLAN")
    if not trade_plans:
        lines.append("No actionable long setup passed the current rules and risk filters. No trade is suggested.")
    for plan in trade_plans:
        lines.extend([
            f"{plan['symbol']}: entry trigger USD {float(plan['entry_trigger']):.2f}",
            f"  Stop USD {float(plan['stop']):.2f}; target USD {float(plan['target']):.2f}; "
            f"reward/risk {float(plan['reward_risk_ratio']):.1f}:1.",
            f"  Maximum calculated size: {plan['shares']} shares; "
            f"notional USD {float(plan['estimated_position_value']):.2f}; "
            f"planned risk USD {float(plan['estimated_risk']):.2f}.",
            f"  Condition: {plan['condition']}",
            "  This is a conditional research plan, not an instruction or order.",
        ])
    lines.append("")
    lines.append("Risk note: sizing is capped by the configured daily risk budget and per-position notional limit.")
    return "\n".join(lines)
