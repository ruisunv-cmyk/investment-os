from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import html as html_lib
import re

from .portfolio import (
    HOLDINGS,
    HOLDING_BY_SYMBOL,
    MARKET_PROXIES,
    NON_US_HOLDINGS,
    TRADING_ACCOUNT_TYPE,
    TRADING_CAPITAL_CHF,
    TRADING_STYLE,
)


NEW_YORK = ZoneInfo("America/New_York")
ZURICH = ZoneInfo("Europe/Zurich")

EDUCATION_TOPICS = [
    ("What is the VIX?", "The VIX estimates expected S&P 500 volatility over roughly the next 30 days using option prices. It is often called the market's fear gauge, but it does not predict whether stocks will rise or fall."),
    ("What are Treasury yields?", "A Treasury yield is the return investors demand to hold US government debt. Higher yields can make bonds more attractive relative to stocks and can raise financing costs for companies."),
    ("What is free cash flow?", "Free cash flow is the cash a company generates after paying operating costs and capital expenditure. It helps investors assess whether a business can fund growth without continually raising money."),
    ("What is market breadth?", "Market breadth measures how many stocks participate in a market move. An index can rise because a few large companies rally even while most stocks fall."),
    ("What is the P/E ratio?", "The price-to-earnings ratio compares a share price with the company's earnings per share. It is a valuation measure, not a standalone signal that a stock is cheap or expensive."),
    ("What is dilution?", "Dilution happens when a company issues new shares and each existing share represents a smaller percentage of the company. It matters especially for businesses that repeatedly raise capital."),
    ("What is short interest?", "Short interest is the number of shares investors have sold short but not yet bought back. It can indicate bearish positioning, but published data is delayed and a high value does not guarantee a short squeeze."),
    ("What is a yield curve?", "The yield curve compares interest rates on government bonds with different maturities. Its shape can reflect expectations for inflation, growth and central-bank policy."),
]


def _pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:+.2f}%"


def _bar_metrics(frame) -> dict[str, object] | None:
    if frame is None or frame.empty or len(frame) < 2:
        return None
    last = frame.iloc[-1]
    prior = frame.iloc[-2]
    close = float(last["close"])
    prev_close = float(prior["close"])
    change = ((close / prev_close) - 1) * 100 if prev_close else None
    volume = float(last.get("volume", 0) or 0)
    avg_volume = float(frame["volume"].tail(20).mean()) if "volume" in frame else 0.0
    volume_ratio = volume / avg_volume if avg_volume > 0 else None
    high20 = float(frame["high"].tail(20).max())
    low20 = float(frame["low"].tail(20).min())
    return {
        "close": close,
        "previous_close": prev_close,
        "change_pct": change,
        "volume": volume,
        "volume_ratio": volume_ratio,
        "high20": high20,
        "low20": low20,
        "timestamp": str(last.get("timestamp", "date unavailable")),
    }


def _quote_is_fresh(quote: dict[str, object] | None, max_age_minutes: int = 20) -> bool:
    if not quote or not quote.get("timestamp"):
        return False
    try:
        stamp = datetime.fromisoformat(str(quote["timestamp"]).replace("Z", "+00:00"))
        age = (datetime.now(timezone.utc) - stamp.astimezone(timezone.utc)).total_seconds() / 60
        return -2 <= age <= max_age_minutes
    except (ValueError, TypeError):
        return False


def _market_assessment(market: dict[str, dict[str, object] | None], analyses: dict[str, dict[str, object]]) -> tuple[str, str]:
    core = [market.get(symbol) for symbol in ("SPY", "QQQ", "DIA", "IWM")]
    moves = [float(item["change_pct"]) for item in core if item and item.get("change_pct") is not None]
    if len(moves) < 3:
        return "NEUTRAL", "Not enough verified index-proxy data to classify the broad market."
    positive = sum(value > 0 for value in moves)
    negative = sum(value < 0 for value in moves)
    spy_trend = analyses.get("SPY", {}).get("trend_reading")
    if positive >= 3 and spy_trend in {"ABOVE_BOTH", "ABOVE_20_BELOW_50"}:
        return "BULLISH", "Most major US index ETF proxies advanced and the S&P 500 proxy is above its 50-day trend reference."
    if negative >= 3 and spy_trend in {"BELOW_BOTH", "BELOW_20_ABOVE_50"}:
        return "BEARISH", "Most major US index ETF proxies declined and the S&P 500 proxy is below its 50-day trend reference."
    return "NEUTRAL", "Index-proxy performance and the trend reading are mixed; avoid forcing a directional conclusion."


def _news_lines(news: list[dict[str, object]], max_items: int = 10) -> list[str]:
    if not news:
        return ["No meaningful, source-linked developments were returned by the connected news feeds."]
    lines: list[str] = []
    for item in news[:max_items]:
        importance = str(item.get("importance", "MEDIUM"))
        headline = str(item.get("headline", "Headline unavailable"))
        region = str(item.get("region", "Company / global"))
        category = str(item.get("category", "News"))
        source = str(item.get("source", "Source unavailable"))
        timestamp = str(item.get("created_at", "Timestamp unavailable"))
        lines.extend([
            f"[{importance}] {region} | {category}",
            f"HEADLINE: {headline}",
            f"WHAT HAPPENED: {str(item.get('what_happened') or headline)}",
            f"WHY IT HAPPENED: {str(item.get('why_happened') or 'The source excerpt does not establish the cause. Read the linked source for context.')}",
            f"WHY IT MATTERS: {str(item.get('why_it_matters') or 'Potential implications require source-level verification.')}",
            f"MARKET IMPACT: {str(item.get('market_impact') or 'Direction and magnitude are not established.')}",
            f"PORTFOLIO IMPACT: {str(item.get('portfolio_impact') or 'Check the relevant holding and industry exposure.')}",
            f"SOURCE: {source} | Published: {timestamp}",
        ])
        if item.get("url"):
            lines.append(f"READ SOURCE: {item['url']}")
        lines.append("")
    return lines


def _holding_lines(
    bars: dict[str, object],
    quotes: dict[str, dict[str, object]],
    analyses: dict[str, dict[str, object]],
    report_mode: str,
) -> list[str]:
    lines: list[str] = []
    for holding in HOLDINGS:
        symbol = holding["symbol"]
        name = holding["company"]
        metrics = _bar_metrics(bars.get(symbol))
        lines.append(f"{symbol} | {name} | {holding['market']} | {holding['sector']}")
        if not holding["data_available_via_alpaca"]:
            lines.append("PRICE / VOLUME: London Stock Exchange data is not connected; no RR.L price or return is reported.")
            lines.append("ASSESSMENT: NO ACTION / INSUFFICIENT DATA until a verified LSE data feed is connected.")
            lines.append("")
            continue
        if metrics is None:
            lines.append("PRICE / VOLUME: No daily bar was returned for this symbol by the connected US IEX feed.")
            lines.append("ASSESSMENT: NO ACTION / INSUFFICIENT DATA; no price or return is inferred.")
            lines.append("")
            continue

        quote = quotes.get(symbol)
        if report_mode == "PRE_MARKET" and _quote_is_fresh(quote):
            lines.append(
                f"LATEST IEX QUOTE: USD {float(quote['mid']):.2f} | quote timestamp {quote['timestamp']} UTC "
                "(extended-hours availability is not guaranteed)."
            )
        elif report_mode == "PRE_MARKET":
            lines.append("PRE-MARKET QUOTE: No fresh IEX quote was available at report time; previous close is shown below.")
        lines.append(
            f"PREVIOUS / LATEST COMPLETED CLOSE: USD {float(metrics['close']):.2f} | "
            f"daily change {_pct(metrics['change_pct'])} | source timestamp {metrics['timestamp']}."
        )
        benchmark_metrics = _bar_metrics(bars.get("SPY"))
        if benchmark_metrics and metrics.get("change_pct") is not None and benchmark_metrics.get("change_pct") is not None:
            relative = float(metrics["change_pct"]) - float(benchmark_metrics["change_pct"])
            lines.append(f"RELATIVE PERFORMANCE: {relative:+.2f} percentage points versus the S&P 500 ETF proxy for the session.")
        lines.append(
            f"VOLUME: {metrics['volume']:,.0f} shares; "
            + (
                f"{float(metrics['volume_ratio']):.2f}x the 20-session average."
                if metrics["volume_ratio"] is not None else "20-session comparison unavailable."
            )
        )
        lines.append(
            f"TECHNICAL RANGE: 20-session high USD {float(metrics['high20']):.2f}; "
            f"20-session low USD {float(metrics['low20']):.2f}."
        )
        analysis = analyses.get(symbol)
        if analysis and analysis.get("signal") not in {"INSUFFICIENT_DATA", "DATA_QUALITY_WARNING"}:
            ema200_text = (
                f" | EMA200 {float(analysis['ema200']):.2f}"
                if analysis.get("ema200") is not None else " | EMA200 unavailable (requires 200 daily bars)"
            )
            lines.append(
                f"TECHNICAL STATUS: {analysis.get('signal')} | RSI {float(analysis['rsi']):.1f} | "
                f"EMA20 {float(analysis['ema20']):.2f} | EMA50 {float(analysis['ema50']):.2f}"
                + ema200_text + "."
            )
        else:
            lines.append("TECHNICAL STATUS: Insufficient reliable data.")
        lines.append("FUNDAMENTALS / ANALYST CHANGES / INSTITUTIONAL OWNERSHIP / INSIDER ACTIVITY: No dedicated verified data provider is connected yet.")
        lines.append("POSITION P&L: Not calculated because share quantity and cost basis have not been supplied.")
        lines.append("PORTFOLIO LABEL: WATCH / NO ACTION until verified fundamental and position data are available.")
        lines.append("")
    return lines


def _market_dashboard_lines(
    bars: dict[str, object],
    quotes: dict[str, dict[str, object]],
    report_mode: str,
) -> list[str]:
    lines: list[str] = []
    for symbol, label in MARKET_PROXIES.items():
        metrics = _bar_metrics(bars.get(symbol))
        if metrics is None:
            lines.append(f"{label}: DATA UNAVAILABLE.")
            continue
        value = f"USD {float(metrics['close']):.2f} | daily change {_pct(metrics['change_pct'])}"
        quote = quotes.get(symbol)
        if report_mode == "PRE_MARKET" and _quote_is_fresh(quote):
            value += f" | latest IEX quote USD {float(quote['mid']):.2f} at {quote['timestamp']} UTC"
        lines.append(f"{symbol} — {label}: {value} | data timestamp {metrics['timestamp']}.")
    lines.extend([
        "FUTURES (S&P 500 / Nasdaq-100 / Dow / Russell 2000), VIX, DXY, spot Treasury yields and Bitcoin: no verified feed connected; not inferred from ETF proxies.",
        "Important: SPY/QQQ/DIA/IWM/GLD/USO/TLT/UUP are ETF proxies, not the index, futures contract, spot commodity, bond yield or dollar index itself.",
    ])
    return lines


def _opportunity_lines(
    analyses: dict[str, dict[str, object]],
    plans: list[dict[str, object]],
    report_mode: str,
) -> list[str]:
    eligible = [
        (symbol, item) for symbol, item in analyses.items()
        if item.get("signal") == "BULLISH_SETUP"
    ]
    eligible.sort(key=lambda pair: float(pair[1].get("setup_score") or 0), reverse=True)
    lines = [
        "Scanner coverage is a curated liquid watchlist, not every US-listed stock.",
        "A technical setup is a candidate for research, not a trade instruction.",
    ]
    if not eligible:
        lines.append("NO HIGH-CONVICTION SETUP: no symbol in the curated universe passed all current bullish technical rules.")
        return lines
    plan_by_symbol = {str(item["symbol"]): item for item in plans}
    for symbol, item in eligible[:5]:
        lines.append(f"{symbol}: BULLISH TECHNICAL WATCH | latest close USD {float(item['price']):.2f}; RSI {float(item['rsi']):.1f}; ATR USD {float(item['atr']):.2f}.")
        plan = plan_by_symbol.get(symbol)
        if plan:
            lines.append(
                f"  Conditional trigger USD {float(plan['entry_trigger']):.2f}; "
                f"stop reference USD {float(plan['stop']):.2f}; "
                f"target reference USD {float(plan['target']):.2f}; "
                f"reward/risk {float(plan['reward_risk_ratio']):.1f}:1."
            )
            lines.append("  Share quantity is withheld until live CHF/USD conversion and available cash are reconciled.")
        lines.append("  Confidence: LOW to MEDIUM; based on technical rules only. Fundamental catalysts and full-market breadth are not connected.")
    return lines


def render_intelligence_report(
    report_mode: str,
    bars: dict[str, object],
    quotes: dict[str, dict[str, object]],
    analyses_list: list[dict[str, object]],
    news: list[dict[str, object]],
    trade_plans: list[dict[str, object]],
    news_errors: list[str],
    trading_capital_chf: float,
) -> str:
    mode = report_mode.upper()
    if mode not in {"PRE_MARKET", "POST_MARKET"}:
        raise ValueError("report_mode must be PRE_MARKET or POST_MARKET.")

    now_zurich = datetime.now(timezone.utc).astimezone(ZURICH)
    now_ny = datetime.now(timezone.utc).astimezone(NEW_YORK)
    analyses = {str(item.get("symbol")): item for item in analyses_list}
    outlook, outlook_reason = _market_assessment(
        {symbol: _bar_metrics(bars.get(symbol)) for symbol in MARKET_PROXIES},
        analyses,
    )
    mode_title = "PRE-MARKET INTELLIGENCE" if mode == "PRE_MARKET" else "POST-MARKET INTELLIGENCE"
    date_label = now_ny.strftime("%d %b %Y")
    lines = [
        "PERSONAL INVESTMENT INTELLIGENCE",
        f"{mode_title} | {date_label}",
        f"Generated {now_zurich.strftime('%Y-%m-%d %H:%M')} Europe/Zurich | {now_ny.strftime('%Y-%m-%d %H:%M')} America/New_York",
        "GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.",
        "",
        "EXECUTIVE MARKET SNAPSHOT",
        f"Overall market assessment: {outlook}.",
        f"Reason: {outlook_reason}",
        f"Research confidence: LOW to MEDIUM; market direction is a rule-based summary of ETF proxies, not a forecast.",
        "",
        "MARKET DASHBOARD",
    ]
    lines.extend(_market_dashboard_lines(bars, quotes, mode))
    lines.append("")

    if mode == "PRE_MARKET":
        lines.extend([
            "GLOBAL TOP NEWS — PRIORITISED",
            "Coverage includes broad GDELT-indexed global headlines and Alpaca company/market news. Headlines are leads; read linked sources before acting.",
        ])
        lines.extend(_news_lines(news, 10))
        lines.extend([
            "ECONOMIC CALENDAR",
            "No dedicated verified economic-calendar provider is connected. Today’s CPI/PPI/jobs/GDP/PMI and central-bank event schedule, previous readings, consensus and actuals are therefore not populated. No event values are invented.",
            "",
            "CORPORATE EARNINGS & MAJOR ANNOUNCEMENTS",
            "Company announcements detected in connected news feeds are shown above. A verified forward earnings-calendar provider is not connected; upcoming release dates and before/after-close labels are unavailable.",
            "",
            "PERSONAL PORTFOLIO INTELLIGENCE — SIX HOLDINGS",
        ])
        lines.extend(_holding_lines(bars, quotes, analyses, mode))
        lines.extend([
            "US MARKET OPPORTUNITY SCANNER",
        ])
        lines.extend(_opportunity_lines(analyses, trade_plans, mode))
        lines.extend([
            "",
            "TODAY'S STRATEGY",
            f"Market regime: {outlook}. {outlook_reason}",
            "Long-term holdings and the CHF 1,000 short-term cash account are analysed separately.",
            f"Short-term account: CHF {trading_capital_chf:,.0f} | {TRADING_STYLE} | {TRADING_ACCOUNT_TYPE}. No leverage, margin or automated execution.",
            "Priority: preserve capital, wait for evidence, and do not force a trade on a quiet or mixed day.",
            "Key limitations today: full-market screener, live futures/VIX/spot FX, economic calendar, dedicated fundamentals/analyst data and London equity data are not connected.",
        ])
    else:
        lines.extend([
            "US MARKET CLOSING REPORT",
            "The latest completed daily bars below provide the market close and percentage change. ETF proxies are not the official index closing values.",
        ])
        lines.extend(_market_dashboard_lines(bars, quotes, mode))
        lines.extend([
            "",
            "BIGGEST MOVERS — CURATED WATCHLIST",
        ])
        movers: list[tuple[str, float]] = []
        for symbol, frame in bars.items():
            metrics = _bar_metrics(frame)
            if metrics and metrics.get("change_pct") is not None:
                movers.append((symbol, float(metrics["change_pct"])))
        movers.sort(key=lambda pair: abs(pair[1]), reverse=True)
        if movers:
            for symbol, change in movers[:8]:
                lines.append(f"{symbol}: {_pct(change)} on the latest completed session.")
        else:
            lines.append("No verified daily mover data available.")
        lines.extend([
            "",
            "GLOBAL NEWS RECAP — NEW DEVELOPMENTS",
        ])
        lines.extend(_news_lines(news, 10))
        lines.extend([
            "PERSONAL PORTFOLIO PERFORMANCE — SIX HOLDINGS",
        ])
        lines.extend(_holding_lines(bars, quotes, analyses, mode))
        lines.extend([
            "INSTITUTIONAL & INSIDER ACTIVITY",
            "SEC 13F ownership, insider transactions, short-interest updates, options flow and block-trade feeds are not connected. Regulatory filings are delayed disclosures and will not be presented as real-time activity.",
            "",
            "SHORT-TERM TRADING REVIEW",
            f"Trading account: CHF {trading_capital_chf:,.0f} | {TRADING_STYLE} | {TRADING_ACCOUNT_TYPE}.",
            "No user-confirmed executions or broker transaction feed are connected. The system will not assume that any research idea was traded.",
            "Current actionable setup review:",
        ])
        lines.extend(_opportunity_lines(analyses, trade_plans, mode))
        lines.extend([
            "",
            "NEXT SESSION OUTLOOK — THREE SCENARIOS",
            "BULLISH: more than one major index ETF proxy advances, the SPY proxy remains above its 50-day trend reference, and no adverse high-impact catalyst invalidates the move.",
            "BASE CASE: index proxies and trend indicators remain mixed; wait for clearer breadth, company catalysts and economic data rather than forcing a position.",
            "BEARISH: broad ETF proxies weaken, the SPY proxy falls below its 50-day trend reference, or a verified macro/geopolitical shock materially changes risk appetite.",
            "These are conditional scenarios, not price predictions. Each scenario is invalidated by contrary price action or new verified information.",
            "",
            "DAILY FINANCIAL EDUCATION",
        ])
        topic, definition = EDUCATION_TOPICS[now_ny.timetuple().tm_yday % len(EDUCATION_TOPICS)]
        lines.append(f"{topic} {definition}")

    if news_errors:
        lines.extend([
            "",
            "DATA QUALITY & CONNECTIVITY",
            "One or more news feeds were unavailable: " + ", ".join(sorted(set(news_errors))) + ".",
        ])
    lines.extend([
        "",
        "DATA SOURCES & LIMITATIONS",
        "Market bars and latest quotes: Alpaca IEX feed. IEX is one exchange feed, not the consolidated SIP feed; pre-market quotes may be unavailable or incomplete.",
        "Global headlines: GDELT-indexed news; company-specific headlines: Alpaca News. Headline classification is heuristic and not a substitute for opening the source article.",
        "The following are not connected yet: official global macro calendar, FRED macro series, SEC ownership/insider workflows, verified company financial statements and analyst estimates, options flow, London Stock Exchange prices, spot FX/commodities, VIX and index futures.",
        "No position size, cost basis or personal portfolio P&L is calculated because quantities and cost bases have not been supplied.",
        "",
        "FINAL ACTION SUMMARY",
        "WHAT MATTERS: use the market snapshot and verified news to understand the environment before reviewing individual holdings.",
        "WHAT TO MONITOR: company-specific catalysts, trend changes, unusual volume and upcoming verified economic releases.",
        "WHAT TO AVOID: reacting to a single indicator, treating headlines as confirmed causes, or forcing a trade when evidence is mixed.",
        "NO ACTION is a valid outcome.",
        "",
        "This is an advisory-only research report, not personalised financial advice. No orders are submitted, modified or cancelled.",
    ])
    return "\n".join(lines)


def render_report(
    results: list[dict[str, object]],
    backtests: dict[str, dict[str, object]] | None = None,
    news: list[dict[str, object]] | None = None,
    trade_plans: list[dict[str, object]] | None = None,
    news_error: str | None = None,
    daily_risk_budget_usd: float = 10.0,
    max_position_value_usd: float = 250.0,
    report_mode: str = "POST_MARKET",
) -> str:
    """Backward-compatible lightweight report entry point."""
    lines = [
        "US MARKET DAILY RESEARCH",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "ADVISORY ONLY — no orders are placed.",
    ]
    for item in results:
        lines.append(f"{item.get('symbol')}: {item.get('signal')}")
    if news_error:
        lines.append(f"News unavailable: {news_error}")
    if not results:
        lines.append("No market data available.")
    return "\n".join(lines)


def render_html_report(report_text: str, report_mode: str = "POST_MARKET") -> str:
    """Responsive, email-client-friendly HTML layout with a plain-text fallback."""
    lines = report_text.splitlines()
    title = lines[0] if lines else "PERSONAL INVESTMENT INTELLIGENCE"
    subtitle = lines[1] if len(lines) > 1 else ""
    timestamp = lines[2] if len(lines) > 2 else ""
    mode = "PRE_MARKET" if report_mode.upper() == "PRE_MARKET" else "POST_MARKET"
    badge = "PRE-MARKET INTELLIGENCE" if mode == "PRE_MARKET" else "POST-MARKET INTELLIGENCE"

    sections: list[tuple[str, list[str]]] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    for line in lines[3:]:
        if line.isupper() and len(line) < 90 and line.strip():
            if current_heading is not None:
                sections.append((current_heading, current_lines))
            current_heading = line
            current_lines = []
        else:
            current_lines.append(line)
    if current_heading is not None:
        sections.append((current_heading, current_lines))
    elif current_lines:
        sections.append(("REPORT", current_lines))

    def linkify(value: str) -> str:
        escaped = html_lib.escape(value)
        return re.sub(
            r"(https?://[^\s<>]+)",
            lambda match: (
                '<a href="' + html_lib.escape(match.group(1), quote=True)
                + '" style="color:#3978D5;text-decoration:underline;">'
                + match.group(1) + "</a>"
            ),
            escaped,
        )

    blocks: list[str] = []
    for heading, section_lines in sections:
        blocks.append(
            '<tr><td style="padding:22px 24px 8px 24px;">'
            '<div style="font-size:17px;font-weight:700;color:#172033;border-bottom:2px solid #E4E8EF;padding-bottom:9px;">'
            + html_lib.escape(heading)
            + "</div></td></tr>"
        )
        for line in section_lines:
            if not line.strip():
                continue
            if line.startswith("[CRITICAL]") or line.startswith("[HIGH]"):
                background = "#FCE8E8" if line.startswith("[CRITICAL]") else "#FFF2E0"
                color = "#A61B1B" if line.startswith("[CRITICAL]") else "#9A5A00"
                blocks.append(
                    '<tr><td style="padding:4px 24px;"><div style="padding:9px 12px;border-radius:7px;background:'
                    + background + ';color:' + color + ';font-size:12px;font-weight:700;">'
                    + linkify(line) + "</div></td></tr>"
                )
                continue
            if line.startswith("BUY") or line.startswith("AVOID") or line.startswith("NO HIGH-CONVICTION"):
                blocks.append(
                    '<tr><td style="padding:4px 24px;"><div style="padding:10px 13px;background:#F4F6F9;border-left:3px solid #3978D5;border-radius:6px;">'
                    + linkify(line) + "</div></td></tr>"
                )
                continue
            indent = line.startswith("  ")
            style = (
                "padding:3px 24px 3px 38px;font-size:12px;color:#64748B;line-height:1.6;"
                if indent
                else "padding:4px 24px;font-size:13px;color:#172033;line-height:1.65;"
            )
            blocks.append('<tr><td style="' + style + '">' + linkify(line.strip()) + "</td></tr>")

    return (
        '<!doctype html><html><body style="margin:0;padding:0;background:#F4F6F9;font-family:Inter,Arial,Helvetica,sans-serif;color:#172033;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F4F6F9;"><tr><td align="center" style="padding:22px 8px;">'
        '<table role="presentation" width="700" cellpadding="0" cellspacing="0" style="width:100%;max-width:700px;background:#FFFFFF;border-radius:12px;overflow:hidden;">'
        '<tr><td style="padding:26px 28px;background:#101D32;color:#FFFFFF;">'
        '<div style="font-size:11px;letter-spacing:1.6px;color:#BDCBDE;font-weight:700;">PERSONAL INVESTMENT INTELLIGENCE</div>'
        '<h1 style="margin:12px 0 7px 0;font-size:25px;line-height:1.3;color:#FFFFFF;">'
        + html_lib.escape(badge)
        + '</h1><div style="font-size:14px;color:#FFFFFF;font-weight:600;">'
        + html_lib.escape(subtitle)
        + '</div><div style="margin-top:8px;font-size:12px;color:#BDCBDE;">'
        + html_lib.escape(timestamp)
        + '</div><div style="margin-top:14px;font-size:11px;letter-spacing:1px;color:#9FB4D0;">GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.</div>'
        '</td></tr>'
        + "".join(blocks)
        + '<tr><td style="padding:20px 24px;background:#F4F6F9;border-top:1px solid #E4E8EF;font-size:11px;line-height:1.6;color:#64748B;">'
        'ADVISORY ONLY · No orders are executed. Data availability, timestamps and limitations are identified in the report. '
        'If HTML is unavailable, use the plain-text alternative.'
        '</td></tr></table></td></tr></table></body></html>'
    )
