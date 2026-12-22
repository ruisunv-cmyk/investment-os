from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo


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
) -> str:
    backtests = backtests or {}
    news = news or []
    trade_plans = trade_plans or []

    generated = datetime.now(timezone.utc).astimezone(ZoneInfo("Europe/Zurich"))
    bullish_count = sum(item.get("signal") == "BULLISH_SETUP" for item in results)
    bearish_count = sum(item.get("signal") == "BEARISH_SETUP" for item in results)
    clear_count = bullish_count + bearish_count

    lines = [
        "美国市场每日投资简报（新手版）",
        f"生成时间：{generated.strftime('%Y-%m-%d %H:%M')}（瑞士时间）",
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
        lines.append(f"  最新收盘价：USD {price:.2f}")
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
