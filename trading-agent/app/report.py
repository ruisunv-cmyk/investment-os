from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import html as html_lib
import re


SYMBOL_NAMES = {
    "SPY": "标普500 ETF",
    "QQQ": "纳斯达克100 ETF",
    "AAPL": "苹果",
    "MSFT": "微软",
    "NVDA": "英伟达",
}

SIGNAL_NAMES = {
    "BULLISH_SETUP": "偏多观察信号",
    "BEARISH_SETUP": "偏空观察信号",
    "NO_CLEAR_SETUP": "方向暂不明确",
    "INSUFFICIENT_DATA": "数据不足",
    "DATA_QUALITY_WARNING": "数据质量警告",
}

NEWS_RISK_NAMES = {"HIGH": "高风险关键词", "WATCH": "值得留意", "NORMAL": "未命中明显风险词"}
NEWS_SENTIMENT_NAMES = {"POSITIVE": "偏正面", "NEGATIVE": "偏负面", "NEUTRAL": "中性"}


def _trend_text(reading: str) -> str:
    return {
        "ABOVE_BOTH": "股价在20日线和50日线之上，趋势结构偏强。",
        "BELOW_BOTH": "股价在20日线和50日线之下，趋势结构偏弱。",
        "ABOVE_20_BELOW_50": "股价高于20日线、但仍低于50日线：短期相对强一些，中期趋势尚未转强。",
        "BELOW_20_ABOVE_50": "股价低于20日线、但仍高于50日线：短期有所转弱，中期结构还未完全转弱。",
        "AROUND_AVERAGES": "股价贴近趋势线，暂时没有清晰方向。",
    }.get(reading, "趋势数据不足，暂时无法判断。")


def _rsi_text(value: float, reading: str) -> str:
    label = {
        "VERY_WEAK": "很弱，可能接近超卖区",
        "WEAK": "偏弱",
        "NEUTRAL": "中性",
        "STRONG": "偏强",
        "VERY_STRONG": "很强，可能接近超买区",
    }.get(reading, "无法分类")
    return f"RSI {value:.1f}（{label}）。一般低于30才称为超卖，高于70才称为超买；这都不是自动买卖信号。"


def _macd_text(reading: str) -> str:
    if reading == "POSITIVE":
        return "MACD柱为正：短期动能相对改善，但不能单独证明股价会继续上涨。"
    return "MACD柱为负：短期向上动能偏弱。"


def _plain_summary(item: dict[str, object]) -> str:
    signal = item.get("signal")
    trend = item.get("trend_reading")
    macd_reading = item.get("macd_reading")
    if signal == "BULLISH_SETUP":
        return "多项条件同时偏强。仍需等待下方的价格触发条件；这不是立即买入指令。"
    if signal == "BEARISH_SETUP":
        return "多项条件同时偏弱。它表示风险偏弱，不代表应该做空或立即卖出。"
    if signal == "DATA_QUALITY_WARNING":
        return "价格数据出现异常跳变，暂时不要依赖这只股票的指标或回测结果。"
    if signal == "INSUFFICIENT_DATA":
        return "历史数据不够，暂时无法可靠计算指标。"
    if trend == "ABOVE_20_BELOW_50":
        return "短期和中期趋势不一致，所以模型没有确认偏多或偏空信号。"
    if trend == "BELOW_BOTH" and macd_reading == "POSITIVE":
        return "整体趋势偏弱，但短期动能读数正在改善；两类指标互相矛盾，因此先观察。"
    if trend == "BELOW_BOTH":
        return "股价处于两条趋势线之下，表现偏弱，但仍未满足模型全部偏空条件。"
    if trend == "AROUND_AVERAGES":
        return "股价贴近趋势线，方向不明显，暂时没有足够优势。"
    return "指标没有形成一致方向，暂时没有明确入场条件。"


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
    backtests = backtests or {}
    news = news or []
    trade_plans = trade_plans or []

    generated = datetime.now(timezone.utc).astimezone(ZoneInfo("Europe/Zurich"))
    report_mode = report_mode.upper()
    if report_mode not in {"PRE_MARKET", "POST_MARKET"}:
        raise ValueError("report_mode must be PRE_MARKET or POST_MARKET.")
    mode_label = "盘前简报（纽约 08:45，开盘前45分钟）" if report_mode == "PRE_MARKET" else "盘后简报（纽约 16:30，收盘后30分钟）"
    bullish_count = sum(item.get("signal") == "BULLISH_SETUP" for item in results)
    bearish_count = sum(item.get("signal") == "BEARISH_SETUP" for item in results)
    clear_count = bullish_count + bearish_count

    lines = [
        f"美国市场每日投资简报｜{mode_label}",
        f"生成时间：{generated.strftime('%Y-%m-%d %H:%M')}（瑞士时间）",
        "",
        "【本期报告怎么看】",
        (
            "本邮件在美股开盘前生成。行情部分使用最近一个已完成交易日的日线数据，"
            "不包含实时盘前报价、股指期货或盘前成交量；新闻窗口为最近18小时。"
            if report_mode == "PRE_MARKET"
            else "本邮件在美股常规交易时段结束后生成。行情部分使用最近一个已完成交易日的日线数据；"
                 "新闻窗口为最近24小时。"
        ),
        "",
        "【先看结论】",
    ]
    if not results:
        lines.append("没有取得监控列表的行情数据。")
    elif clear_count == 0:
        lines.append("今天没有任何标的同时满足模型设定的偏多或偏空条件。")
        lines.append("对新手的读法：这份报告没有给出明确的入场机会；先观察，不必为了交易而交易。")
    else:
        lines.append(f"今天有 {bullish_count} 个偏多观察信号、{bearish_count} 个偏空观察信号。")
        lines.append("信号仅供进一步研究，不是自动买入或卖出指令。")

    lines.extend([
        "",
        "【你正在看的是什么】",
        "SPY = 标普500 ETF；QQQ = 纳斯达克100 ETF；AAPL = 苹果；MSFT = 微软；NVDA = 英伟达。",
        "ETF是一篮子股票，不是单一公司股票。",
        "",
        "【逐只股票怎么读】",
    ])

    for item in results:
        symbol = str(item.get("symbol", "未知"))
        signal = str(item.get("signal", "UNKNOWN"))
        label = SIGNAL_NAMES.get(signal, signal)
        lines.append(f"{symbol}（{SYMBOL_NAMES.get(symbol, '个股')}）— {label}")

        if signal in {"INSUFFICIENT_DATA", "DATA_QUALITY_WARNING"}:
            for note in item.get("notes", []):
                lines.append(f"  数据提示：{note}")
            lines.append("")
            continue

        price = float(item["price"])
        ema20 = float(item["ema20"])
        ema50 = float(item["ema50"])
        rsi_value = float(item["rsi"])
        atr_value = float(item["atr"])
        atr_pct = float(item.get("atr_pct", 0.0))
        session_change = float(item.get("session_change_pct", 0.0))
        change_word = "上涨" if session_change > 0 else "下跌" if session_change < 0 else "持平"
        session_label = "上一交易日" if report_mode == "PRE_MARKET" else "最近完成的交易日"
        lines.append(f"  {session_label}收盘价：USD {price:.2f}（较前一交易日{change_word} {abs(session_change):.2f}%）")
        lines.append(
            f"  当日开盘/最高/最低：USD {float(item.get('session_open', price)):.2f} / "
            f"{float(item.get('session_high', price)):.2f} / {float(item.get('session_low', price)):.2f}"
        )
        lines.append(f"  趋势：20日线 USD {ema20:.2f}；50日线 USD {ema50:.2f}。{_trend_text(str(item.get('trend_reading', '')))}")
        lines.append(f"  RSI：{_rsi_text(rsi_value, str(item.get('rsi_reading', '')))}")
        lines.append(f"  动能：{_macd_text(str(item.get('macd_reading', '')))}")
        volatility = "较高" if atr_pct >= 4 else "偏高" if atr_pct >= 2 else "中等" if atr_pct >= 1 else "相对较低"
        lines.append(
            f"  波动：ATR约 USD {atr_value:.2f}，相当于股价的 {atr_pct:.2f}%（近期典型日波动幅度，方向不确定，{volatility}）。"
        )
        lines.append(f"  一句话理解：{_plain_summary(item)}")
        lines.append("")

    lines.extend([
        "【这些指标的简单定义】",
        "20日线：更关注最近约20个交易日的价格趋势；50日线：观察约50个交易日的中期趋势。",
        "RSI：动能强弱指标；低于30常被称为超卖，高于70常被称为超买，但不代表必然反转。",
        "MACD柱：正值表示MACD线在信号线上方；负值表示在下方。它只是一项动能参考。",
        "ATR：近期典型波动幅度，不是预测明天会涨跌多少。",
        "",
        "【历史策略测试：这套规则过去表现如何】",
        "模型规则：20日线/50日线趋势 + MACD动能 + RSI区间；以前一交易日收盘数据判断，下一交易日开盘模拟进场。",
        "模拟使用ATR止损和2倍ATR目标，并假设每次进出场各有5个基点滑点；不含税费和佣金。",
    ])

    if not backtests:
        lines.append("目前没有历史回测数据。")
    for symbol, metrics in backtests.items():
        if metrics.get("status") != "OK":
            lines.append(f"{symbol}：暂不报告绩效（{metrics.get('status')}）：{metrics.get('note', '')}")
            continue
        pf = metrics.get("profit_factor")
        pf_text = str(pf) if pf is not None else "无法计算"
        ret = float(metrics["total_return_pct"])
        benchmark = float(metrics["benchmark_return_pct"])
        verdict = "回测中盈利总额大于亏损总额" if isinstance(pf, (int, float)) and pf > 1 else "回测中亏损总额不低于盈利总额" if isinstance(pf, (int, float)) else "交易样本不足以判断盈亏因子"
        lines.append(
            f"{symbol}（{metrics.get('start_date')}至{metrics.get('end_date')}）："
            f"交易 {metrics['trade_count']} 次；胜率 {float(metrics['win_rate_pct']):.1f}%；"
            f"盈亏因子 {pf_text}；策略收益 {ret:.2f}%；"
            f"同区间20%仓位买入持有收益 {benchmark:.2f}%；"
            f"最大回撤 {float(metrics['max_drawdown_pct']):.2f}%。"
        )
        lines.append(f"  解读：{verdict}。历史模拟不是未来保证；回测结果也不等于实盘收益。")
    lines.extend([
        "胜率=盈利交易占全部交易的比例；盈亏因子=总盈利金额除以总亏损金额；高于1才代表毛盈利大于毛亏损。",
        "最大回撤=模拟账户从某个高点跌到之后低点的最大幅度。比较策略和基准时，要同时看收益和回撤。",
        "",
        "【过去24小时新闻】",
    ])

    if news_error:
        lines.append(f"新闻源暂时不可用（错误类型：{news_error}）。")
    elif not news:
        lines.append("没有取得监控股票相关的新闻。")
    else:
        for article in news[:10]:
            symbols = ",".join(str(s) for s in article.get("symbols", [])) or "未标注股票"
            risk = NEWS_RISK_NAMES.get(str(article.get("risk_level")), str(article.get("risk_level")))
            sentiment = NEWS_SENTIMENT_NAMES.get(str(article.get("sentiment")), str(article.get("sentiment")))
            lines.append(f"{symbols}｜{risk}｜{sentiment}｜{article.get('headline')}")
            if article.get("risk_terms"):
                lines.append("  命中的风险词：" + "、".join(str(t) for t in article["risk_terms"]))
            if article.get("url"):
                lines.append("  原文：" + str(article["url"]))
        lines.append("说明：新闻分类目前使用关键词规则，不是人工核实，也不是经过训练的金融新闻AI模型。请打开原文确认。")
    lines.append("")

    lines.append("【条件交易计划：只有条件满足时才进一步研究】")
    if not trade_plans:
        lines.append("今天没有标的通过全部入场和风险过滤条件。没有建议的候选交易。")
    for plan in trade_plans:
        lines.extend([
            f"{plan['symbol']}：观察触发价 USD {float(plan['entry_trigger']):.2f}",
            f"  参考止损 USD {float(plan['stop']):.2f}；参考目标价 USD {float(plan['target']):.2f}；计划盈亏比 1:{float(plan['reward_risk_ratio']):.1f}。",
            f"  模型计算上限 {plan['shares']} 股；对应金额约 USD {float(plan['estimated_position_value']):.2f}；计划风险约 USD {float(plan['estimated_risk']):.2f}。",
            f"  条件：{plan['condition']}",
            "  注意：触发价不是买入订单；止损也不保证能按指定价格成交，跳空时实际损失可能更大。",
        ])
    lines.extend([
        "",
        "【当前风险参数】",
        f"单日总风险预算：USD {daily_risk_budget_usd:.2f}；单只股票金额上限：USD {max_position_value_usd:.2f}。",
        "",
        "【你每天只需先看这三件事】",
        "1. 先看最上面的结论：今天有没有符合规则的候选机会。",
        "2. 再看逐只股票的趋势、RSI和动能是否一致；不要只看某一个指标。",
        "3. 最后看回测和新闻风险。回测不佳或新闻有重大风险时，不要因为出现偏多信号就忽略风险。",
        "",
        "本报告为研究辅助信息，不是个性化投资建议。系统严格只提供分析，不会自动下单。",
    ])
    return "\n".join(lines)



def render_html_report(report_text: str, report_mode: str = "POST_MARKET") -> str:
    """Create a responsive, email-client-friendly HTML edition with a text fallback."""
    lines = report_text.splitlines()
    title = lines[0] if lines else "Investment OS — US Market Briefing"
    timestamp = lines[1] if len(lines) > 1 else ""
    mode = "PRE_MARKET" if report_mode.upper() == "PRE_MARKET" else "POST_MARKET"
    badge = "盘前 · 开盘前45分钟" if mode == "PRE_MARKET" else "盘后 · 收盘后30分钟"

    sections: list[tuple[str, list[str]]] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    for line in lines[2:]:
        if line.startswith("【") and line.endswith("】"):
            if current_heading is not None:
                sections.append((current_heading, current_lines))
            current_heading = line[1:-1]
            current_lines = []
        else:
            current_lines.append(line)
    if current_heading is not None:
        sections.append((current_heading, current_lines))
    elif current_lines:
        sections.append(("简报", current_lines))

    def linkify(value: str) -> str:
        escaped = html_lib.escape(value)
        pattern = r"(https?://[^\s<>]+)"
        return re.sub(
            pattern,
            lambda match: (
                '<a href="' + html_lib.escape(match.group(1), quote=True)
                + '" style="color:#2563eb;text-decoration:underline;">'
                + match.group(1) + "</a>"
            ),
            escaped,
        )

    blocks: list[str] = []
    ticker_pattern = re.compile(r"^([A-Z]{1,6})（(.+?)）— (.+)$")
    for heading, section_lines in sections:
        if not section_lines and not heading:
            continue
        blocks.append(
            '<tr><td style="padding:22px 24px 8px 24px;">'
            '<div style="font-size:17px;font-weight:700;color:#10223d;border-bottom:2px solid #e8edf5;padding-bottom:9px;">'
            + html_lib.escape(heading)
            + "</div></td></tr>"
        )
        rendered: list[str] = []
        for line in section_lines:
            if not line.strip():
                continue
            match = ticker_pattern.match(line)
            if match:
                symbol, name, status = match.groups()
                if "偏多" in status:
                    color, bg = "#166534", "#dcfce7"
                elif "偏空" in status:
                    color, bg = "#991b1b", "#fee2e2"
                elif "警告" in status:
                    color, bg = "#92400e", "#fef3c7"
                else:
                    color, bg = "#475569", "#f1f5f9"
                rendered.append(
                    '<tr><td style="padding:12px 24px 3px 24px;">'
                    '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
                    'style="border:1px solid #e5eaf2;border-radius:10px;background:#ffffff;">'
                    '<tr><td style="padding:12px 14px;">'
                    '<span style="font-size:15px;font-weight:700;color:#10223d;">'
                    + html_lib.escape(symbol + " · " + name)
                    + '</span><span style="float:right;padding:4px 8px;border-radius:20px;background:'
                    + bg + ";color:" + color + ';font-size:12px;font-weight:700;">'
                    + html_lib.escape(status)
                    + "</span></td></tr></table></td></tr>"
                )
                continue
            if "｜" in line and ("高风险" in line or "值得留意" in line or "未命中" in line):
                bg = "#fff1f2" if "高风险" in line else "#f8fafc"
                rendered.append(
                    '<tr><td style="padding:5px 24px;"><div style="padding:10px 12px;background:'
                    + bg + ';border-radius:8px;font-size:13px;line-height:1.6;color:#243247;">'
                    + linkify(line) + "</div></td></tr>"
                )
                continue
            if "没有任何标的同时满足" in line or "没有标的通过全部" in line:
                rendered.append(
                    '<tr><td style="padding:7px 24px;"><div style="padding:13px 15px;background:#fff7ed;'
                    'border-left:4px solid #f59e0b;border-radius:7px;color:#7c2d12;font-weight:600;">'
                    + linkify(line) + "</div></td></tr>"
                )
                continue
            indent = line.startswith("  ")
            style = (
                "padding:3px 24px 3px 38px;font-size:13px;color:#475569;line-height:1.65;"
                if indent
                else "padding:4px 24px;font-size:14px;color:#243247;line-height:1.7;"
            )
            rendered.append(
                '<tr><td style="' + style + '">' + linkify(line.strip()) + "</td></tr>"
            )
        blocks.extend(rendered)

    return (
        '<!doctype html><html><body style="margin:0;padding:0;background:#f1f5f9;'
        'font-family:Arial,Helvetica,sans-serif;color:#243247;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f5f9;">'
        '<tr><td align="center" style="padding:24px 10px;">'
        '<table role="presentation" width="680" cellpadding="0" cellspacing="0" '
        'style="width:100%;max-width:680px;background:#ffffff;border-radius:14px;overflow:hidden;">'
        '<tr><td style="padding:25px 26px;background:#10223d;color:#ffffff;">'
        '<div style="font-size:11px;letter-spacing:1.8px;color:#b8c7dd;font-weight:700;">INVESTMENT OS · US EQUITIES</div>'
        '<h1 style="margin:12px 0 8px 0;font-size:23px;line-height:1.35;color:#ffffff;">'
        + html_lib.escape(title)
        + '</h1><div style="font-size:13px;color:#d4deeb;">'
        + html_lib.escape(timestamp)
        + '</div><div style="display:inline-block;margin-top:14px;padding:6px 11px;border-radius:20px;'
        'background:#dbeafe;color:#1d4ed8;font-size:12px;font-weight:700;">'
        + html_lib.escape(badge)
        + '</div></td></tr>'
        + "".join(blocks)
        + '<tr><td style="padding:22px 24px;background:#f8fafc;border-top:1px solid #e5eaf2;'
        'font-size:12px;line-height:1.6;color:#64748b;">'
        'Advisory only · 不会自动下单。新闻关键词分类和历史回测仅供研究，不保证未来结果。'
        '<br>如邮件客户端无法完整显示，请阅读同一封邮件的纯文字版本。'
        '</td></tr></table></td></tr></table></body></html>'
    )
