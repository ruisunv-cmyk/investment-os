from __future__ import annotations

import html
import re


_HEADING_TRANSLATIONS = {
    "EXECUTIVE MARKET SNAPSHOT": "01 / 今日市场判断",
    "GLOBAL TOP NEWS — PRIORITISED": "03 / 全球重大财经事件",
    "ECONOMIC CALENDAR": "04 / 今日经济日历",
    "CORPORATE EARNINGS & MAJOR ANNOUNCEMENTS": "公司财报与重大公告",
    "PERSONAL PORTFOLIO INTELLIGENCE — SIX HOLDINGS": "05 / 六只持仓：个人投资组合研究",
    "US MARKET OPPORTUNITY SCANNER": "06 / 美国市场机会扫描",
    "TODAY'S STRATEGY": "07 / 今日行动策略",
    "US MARKET CLOSING REPORT": "01 / 美股收盘概览",
    "BIGGEST MOVERS — CURATED WATCHLIST": "02 / 今日重要市场异动",
    "GLOBAL NEWS RECAP — NEW DEVELOPMENTS": "03 / 全球金融新闻回顾",
    "PERSONAL PORTFOLIO PERFORMANCE — SIX HOLDINGS": "04 / 个人投资组合表现",
    "INSTITUTIONAL & INSIDER ACTIVITY": "05 / 机构与内部人士活动",
    "SHORT-TERM TRADING REVIEW": "06 / CHF 1,000 短线交易复盘",
    "NEXT SESSION OUTLOOK — THREE SCENARIOS": "07 / 下一交易日情景分析",
    "DAILY FINANCIAL EDUCATION": "08 / 今日投资知识",
    "DATA QUALITY & CONNECTIVITY": "数据质量与数据源连接状态",
    "DATA SOURCES & LIMITATIONS": "数据来源与局限",
    "FINAL ACTION SUMMARY": "最终行动摘要",
}

_EXACT_TRANSLATIONS = {
    "GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.": "全球市场 · 个人投资组合 · 投资决策",
    "No meaningful, source-linked developments were returned by the connected news feeds.": "已连接的新闻数据源没有返回具备可靠来源链接的重要新进展。",
    "No dedicated verified economic-calendar provider is connected. Today’s CPI/PPI/jobs/GDP/PMI and central-bank event schedule, previous readings, consensus and actuals are therefore not populated. No event values are invented.": "尚未接入经过验证的经济日历数据源，因此今日 CPI、PPI、就业、GDP、PMI 及央行事件、前值、市场预期和实际值暂不显示。系统不会编造事件或数据。",
    "Company announcements detected in connected news feeds are shown above. A verified forward earnings-calendar provider is not connected; upcoming release dates and before/after-close labels are unavailable.": "已连接新闻源识别到的公司公告显示于上方。尚未接入经过验证的前瞻财报日历，因此无法确认即将公布的日期及盘前 / 盘后时段。",
    "The latest completed daily bars below provide the market close and percentage change. ETF proxies are not the official index closing values.": "以下使用最近一个已完成交易日的日线数据展示收盘价与涨跌幅。ETF 代理价格并非指数官方收盘点位。",
    "No verified daily mover data available.": "暂无经过验证的个股异动数据。",
    "SEC 13F ownership, insider transactions, short-interest updates, options flow and block-trade feeds are not connected. Regulatory filings are delayed disclosures and will not be presented as real-time activity.": "尚未接入 SEC 13F 持仓、内部人士交易、Short Interest、Options Flow 和大宗交易数据源。监管文件属于延迟披露，不会被描述为实时资金流。",
    "No user-confirmed executions or broker transaction feed are connected. The system will not assume that any research idea was traded.": "尚未接入券商成交记录，也没有用户确认的实际成交信息。系统不会假设任何研究建议已经执行。",
    "Current actionable setup review:": "当前可执行机会评估：",
    "These are conditional scenarios, not price predictions. Each scenario is invalidated by contrary price action or new verified information.": "以上均为条件情景，不是价格预测。若价格走势相反或出现新的可靠信息，相应情景即失效。",
    "No position size, cost basis or personal portfolio P&L is calculated because quantities and cost bases have not been supplied.": "由于尚未提供持股数量和成本基础，系统不会计算个人持仓市值、成本或盈亏。",
    "NO ACTION is a valid outcome.": "没有合适机会时，NO ACTION（不交易）就是有效结论。",
    "This is an advisory-only research report, not personalised financial advice. No orders are submitted, modified or cancelled.": "本报告仅提供研究参考，不构成个性化投资建议。系统不会提交、修改或取消任何交易订单。",
    "No high-conviction setup: no symbol in the curated universe passed all current bullish technical rules.": "精选观察范围内没有股票通过当前全部看多技术条件，暂未发现高置信度机会。",
    "Scanner coverage is a curated liquid watchlist, not every US-listed stock.": "扫描范围为精选高流动性观察名单，并不覆盖所有美国上市股票。",
    "A technical setup is a candidate for research, not a trade instruction.": "技术形态仅代表研究候选，不构成交易指令。",
    "Long-term holdings and the CHF 1,000 short-term cash account are analysed separately.": "长期持仓与 CHF 1,000 短线现金账户分开分析。",
    "Priority: preserve capital, wait for evidence, and do not force a trade on a quiet or mixed day.": "策略优先级：保护本金、等待证据；市场平淡或方向不明时不强行交易。",
    "Key limitations today: full-market screener, live futures/VIX/spot FX, economic calendar, dedicated fundamentals/analyst data and London equity data are not connected.": "今日主要数据限制：全市场扫描、实时期货 / VIX / 即期外汇、经济日历、公司基本面与分析师数据，以及伦敦市场行情均尚未接通。",
    "Market bars and latest quotes: Alpaca IEX feed. IEX is one exchange feed, not the consolidated SIP feed; pre-market quotes may be unavailable or incomplete.": "行情 K 线与最新报价：Alpaca IEX 数据源。IEX 仅代表单一交易所数据，并非全市场整合 SIP 行情；盘前报价可能缺失或不完整。",
    "Global headlines: GDELT-indexed news; company-specific headlines: Alpaca News. Headline classification is heuristic and not a substitute for opening the source article.": "全球新闻：GDELT 索引新闻；公司新闻：Alpaca News。新闻分类由规则启发式判断，不能替代阅读原始报道。",
    "The following are not connected yet: official global macro calendar, FRED macro series, SEC ownership/insider workflows, verified company financial statements and analyst estimates, options flow, London Stock Exchange prices, spot FX/commodities, VIX and index futures.": "以下数据源尚未接通：官方全球宏观日历、FRED 宏观序列、SEC 持仓 / 内部人士披露、经验证的公司财务报表及分析师预测、Options Flow、伦敦证券交易所行情、即期外汇 / 大宗商品、VIX 和指数期货。",
    "WHAT MATTERS: use the market snapshot and verified news to understand the environment before reviewing individual holdings.": "核心关注：先理解市场环境和经过核实的新闻，再评估单只持仓。",
    "WHAT TO MONITOR: company-specific catalysts, trend changes, unusual volume and upcoming verified economic releases.": "持续观察：公司催化剂、趋势变化、异常成交量，以及即将公布且已核实的经济数据。",
    "WHAT TO AVOID: reacting to a single indicator, treating headlines as confirmed causes, or forcing a trade when evidence is mixed.": "避免事项：仅凭单一指标行动、把新闻标题当成已证实的因果关系，或在证据相互矛盾时强行交易。",
    "PREVIOUS / LATEST COMPLETED CLOSE": "最近一个已完成交易日收盘",
    "20-session comparison unavailable.": "无法与过去 20 个交易日均值比较。",
    "TECHNICAL STATUS: Insufficient reliable data.": "技术状态：可靠数据不足。",
    "FUNDAMENTALS / ANALYST CHANGES / INSTITUTIONAL OWNERSHIP / INSIDER ACTIVITY: No dedicated verified data provider is connected yet.": "基本面 / 分析师评级变化 / 机构持仓 / 内部人士交易：尚未接入专门且经过验证的数据源。",
    "POSITION P&L: Not calculated because share quantity and cost basis have not been supplied.": "个人持仓盈亏：由于尚未提供持股数量和成本基础，暂不计算。",
    "PORTFOLIO LABEL: WATCH / NO ACTION until verified fundamental and position data are available.": "持仓研究标签：在基本面及持仓数据得到验证前，维持 WATCH / NO ACTION。",
    "PRICE / VOLUME: London Stock Exchange data is not connected; no RR.L price or return is reported.": "价格 / 成交量：伦敦证券交易所数据源尚未接通；不报告 RR.L 价格或收益率。",
    "ASSESSMENT: NO ACTION / INSUFFICIENT DATA until a verified LSE data feed is connected.": "评估：在可靠 LSE 行情源接通前，结论为 NO ACTION / INSUFFICIENT DATA。",
    "PRICE / VOLUME: No daily bar was returned for this symbol by the connected US IEX feed.": "价格 / 成交量：已连接的美国 IEX 数据源未返回该股票日线数据。",
    "ASSESSMENT: NO ACTION / INSUFFICIENT DATA; no price or return is inferred.": "评估：NO ACTION / INSUFFICIENT DATA；不会推测价格或收益率。",
    "PRE-MARKET QUOTE: No fresh IEX quote was available at report time; previous close is shown below.": "盘前报价：报告生成时没有可用的新鲜 IEX 报价，以下显示最近收盘价。",
    "FUTURES (S&P 500 / Nasdaq-100 / Dow / Russell 2000), VIX, DXY, spot Treasury yields and Bitcoin: no verified feed connected; not inferred from ETF proxies.": "股指期货（S&P 500 / Nasdaq-100 / Dow / Russell 2000）、VIX、DXY、美国国债即期收益率和 Bitcoin：尚无可靠数据源，不会使用 ETF 代理价格推算。",
    "Important: SPY/QQQ/DIA/IWM/GLD/USO/TLT/UUP are ETF proxies, not the index, futures contract, spot commodity, bond yield or dollar index itself.": "重要说明：SPY / QQQ / DIA / IWM / GLD / USO / TLT / UUP 均为 ETF 代理工具，并非指数本身、期货合约、大宗商品现货、债券收益率或美元指数。",
    "Share quantity is withheld until live CHF/USD conversion and available cash are reconciled.": "在实时 CHF/USD 汇率和可用现金得到核对前，不提供股数建议。",
}

_PREFIX_TRANSLATIONS = (
    ("Overall market assessment:", "整体市场判断："),
    ("Reason:", "判断依据："),
    ("Research confidence:", "研究置信度："),
    ("Market regime:", "市场状态："),
    ("Short-term account:", "短线账户："),
    ("Trading account:", "交易账户："),
    ("Trading account", "交易账户"),
    ("LATEST IEX QUOTE:", "最新 IEX 报价："),
    ("Latest IEX quote:", "最新 IEX 报价："),
    ("PRE-MARKET QUOTE:", "盘前报价："),
    ("PREVIOUS / LATEST COMPLETED CLOSE:", "最近一个已完成交易日收盘："),
    ("RELATIVE PERFORMANCE:", "相对表现："),
    ("VOLUME:", "成交量："),
    ("TECHNICAL RANGE:", "技术区间："),
    ("TECHNICAL STATUS:", "技术状态："),
    ("FUNDAMENTALS / ANALYST CHANGES / INSTITUTIONAL OWNERSHIP / INSIDER ACTIVITY:", "基本面 / 分析师评级变化 / 机构持仓 / 内部人士交易："),
    ("POSITION P&L:", "个人持仓盈亏："),
    ("PORTFOLIO LABEL:", "持仓研究标签："),
    ("PRICE / VOLUME:", "价格 / 成交量："),
    ("ASSESSMENT:", "评估："),
    ("HEADLINE:", "新闻标题："),
    ("WHAT HAPPENED:", "发生了什么："),
    ("WHY IT HAPPENED:", "为什么发生："),
    ("WHY IT MATTERS:", "为什么重要："),
    ("MARKET IMPACT:", "潜在市场影响："),
    ("PORTFOLIO IMPACT:", "对投资组合的影响："),
    ("SOURCE:", "来源："),
    ("READ SOURCE:", "阅读原文："),
    ("Conditional trigger", "条件触发价"),
    ("stop reference", "止损参考价"),
    ("target reference", "目标参考价"),
    ("reward/risk", "风险收益比"),
    ("Confidence:", "置信度："),
)

def localize_report_text(report_text: str) -> str:
    lines = report_text.splitlines()
    if not lines:
        return report_text
    is_post = len(lines) > 1 and lines[1].startswith("POST-MARKET")
    output: list[str] = []
    dashboard_count = 0

    for index, original in enumerate(lines):
        line = original
        if index == 0 and line == "PERSONAL INVESTMENT INTELLIGENCE":
            output.append(line)
            continue
        if index == 1 and line.startswith("PRE-MARKET INTELLIGENCE"):
            line = line.replace("PRE-MARKET INTELLIGENCE", "美股盘前全球投资情报", 1)
        elif index == 1 and line.startswith("POST-MARKET INTELLIGENCE"):
            line = line.replace("POST-MARKET INTELLIGENCE", "美股盘后全球投资研究报告", 1)
        elif index == 2 and line.startswith("Generated "):
            line = line.replace("Generated ", "生成时间：", 1)
            line = line.replace("Europe/Zurich", "瑞士时间").replace("America/New_York", "纽约时间")
        if line == "GLOBAL MARKETS. YOUR PORTFOLIO. BETTER DECISIONS.":
            line = _EXACT_TRANSLATIONS[line]
        elif line == "EXECUTIVE MARKET SNAPSHOT":
            line = "00 / 盘后判断摘要" if is_post else _HEADING_TRANSLATIONS[line]
        elif line == "MARKET DASHBOARD":
            dashboard_count += 1
            line = "02 / 全球市场仪表盘" if dashboard_count == 1 else "收盘行情数据补充（ETF 代理）"
        elif line in _HEADING_TRANSLATIONS:
            line = _HEADING_TRANSLATIONS[line]
        elif line in _EXACT_TRANSLATIONS:
            line = _EXACT_TRANSLATIONS[line]
        else:
            line = line.replace("[CRITICAL]", "[极高重要性]").replace("[HIGH]", "[高重要性]")
            line = line.replace("[MEDIUM]", "[中等重要性]").replace("[LOW]", "[一般重要性]")
            for old, new in _PREFIX_TRANSLATIONS:
                if line.startswith(old):
                    line = new + line[len(old):]
                    break
            line = line.replace(" | Published:", " | 发布时间：")
            line = line.replace("NASDAQ", "纳斯达克").replace("NYSE", "纽约证券交易所")
            line = line.replace("London Stock Exchange", "伦敦证券交易所")
            line = line.replace("LiDAR / autonomous driving", "LiDAR / 自动驾驶")
            line = line.replace("Aerospace / defense / energy", "航空航天 / 国防 / 能源")
            line = line.replace("Digital entertainment / technology", "数字娱乐 / 科技")
            line = line.replace("AI / government technology", "AI / 政府科技")
            line = line.replace("AI / biotechnology", "AI / 生物科技")
            line = line.replace("Electric vehicles / automotive", "电动汽车 / 汽车产业")
            line = line.replace("S&P 500 ETF proxy", "S&P 500 ETF 代理")
            line = line.replace("Nasdaq-100 ETF proxy", "Nasdaq-100 ETF 代理")
            line = line.replace("Dow Jones 30 ETF proxy", "Dow Jones 30 ETF 代理")
            line = line.replace("Russell 2000 ETF proxy", "Russell 2000 ETF 代理")
            line = line.replace("Gold ETF proxy", "黄金 ETF 代理")
            line = line.replace("Crude oil ETF proxy", "原油 ETF 代理")
            line = line.replace("Long-duration US Treasury ETF price proxy", "长期美国国债 ETF 价格代理")
            line = line.replace("US dollar ETF proxy", "美元 ETF 代理")
            line = line.replace("daily change", "日涨跌").replace("data timestamp", "数据时间").replace("quote timestamp", "报价时间")
            line = line.replace("extended-hours availability is not guaranteed", "不保证一定有盘前及盘后交易时段报价")
            line = line.replace("shares;", "股；").replace("versus the S&P 500 ETF proxy for the session", "相较 S&P 500 ETF 代理同期表现")
            line = line.replace("20-session high", "20个交易日最高价").replace("20-session low", "20个交易日最低价")
            line = line.replace("BULLISH TECHNICAL WATCH", "看多技术观察").replace("latest close", "最近收盘价")
            line = re.sub(r"^([A-Z.]+): ([+-]\d+\.\d+%) on the latest completed session\.$", r"\1：最近一个已完成交易日涨跌 \2。", line)
            if line.startswith("Generated "):
                line = line.replace("Generated ", "生成时间：", 1)
            if line.startswith("No meaningful"):
                line = "已连接的新闻数据源没有返回具备可靠来源链接的重要新进展。"
        if line == "PRE-MARKET INTELLIGENCE" or line == "POST-MARKET INTELLIGENCE":
            line = line.replace("PRE-MARKET INTELLIGENCE", "美股盘前全球投资情报").replace("POST-MARKET INTELLIGENCE", "美股盘后全球投资研究报告")
        output.append(line)

    return "\n".join(output)


def _linkify(value: str) -> str:
    escaped = html.escape(value)
    url_pattern = re.compile(r"(https?://[^\s<>]+)")
    return url_pattern.sub(
        lambda match: (
            '<a href="' + html.escape(match.group(1).rstrip(".,;。"), quote=True)
            + '" style="color:#9A7741;text-decoration:underline;">'
            + match.group(1).rstrip(".,;。") + "</a>"
        ),
        escaped,
    )


def _is_section_heading(line: str) -> bool:
    return bool(re.match(r"^(?:0[0-8]|0[0-7]) / ", line)) or line in {
        "公司财报与重大公告",
        "数据质量与数据源连接状态",
        "数据来源与局限",
        "最终行动摘要",
        "收盘行情数据补充（ETF 代理）",
    }


def render_premium_email(report_text: str, report_mode: str = "POST_MARKET") -> str:
    lines = report_text.splitlines()
    title = lines[0] if lines else "PERSONAL INVESTMENT INTELLIGENCE"
    subtitle = lines[1] if len(lines) > 1 else "全球投资情报"
    timestamp = lines[2] if len(lines) > 2 else ""
    tagline = lines[3] if len(lines) > 3 else "全球市场 · 个人投资组合 · 投资决策"
    mode = "PRE_MARKET" if report_mode.upper() == "PRE_MARKET" else "POST_MARKET"

    parts: list[str] = []
    parts.append(
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>PERSONAL INVESTMENT INTELLIGENCE</title>'
        '<style>@media screen and (max-width:620px){.mail-shell{width:100%!important}.mail-pad{padding-left:18px!important;padding-right:18px!important}.mail-title{font-size:27px!important}.section-title{font-size:16px!important}}</style>'
        '</head><body style="margin:0;padding:0;background:#EDF0F3;color:#17253A;font-family:Inter,-apple-system,BlinkMacSystemFont,Segoe UI,PingFang SC,Microsoft YaHei,Arial,sans-serif;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="width:100%;background:#EDF0F3;"><tr><td align="center" style="padding:20px 8px;">'
        '<table class="mail-shell" role="presentation" width="760" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:760px;background:#FFFFFF;border:1px solid #DFE4E9;">'
        '<tr><td style="padding:0;background:#101D32;border-top:3px solid #B99A62;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr><td class="mail-pad" style="padding:34px 42px 29px;">'
        '<div style="font-size:9px;font-weight:800;letter-spacing:2.3px;color:#C8D2DF;">' + html.escape(title) + '</div>'
        '<div class="mail-title" style="font-family:Georgia,Times New Roman,Noto Serif SC,Songti SC,serif;font-size:32px;line-height:1.25;font-weight:600;color:#FFFFFF;margin:17px 0 6px;">' + html.escape(subtitle) + '</div>'
        '<div style="font-size:10px;font-weight:800;letter-spacing:1.8px;color:#C5D2E2;">' + html.escape("盘前研究简报" if mode == "PRE_MARKET" else "盘后研究报告") + '</div>'
        '<div style="font-size:11px;color:#AEBBD0;margin-top:17px;">' + html.escape(timestamp) + '</div>'
        '<div style="font-family:Georgia,Times New Roman,Noto Serif SC,Songti SC,serif;font-size:13px;color:#E4E9EF;margin-top:15px;">' + html.escape(tagline) + '</div>'
        '<div style="font-size:10px;color:#B5C2D1;margin-top:6px;">全球投资研究 · Advisory Only</div>'
        '</td></tr></table></td></tr>'
        '<tr><td class="mail-pad" style="padding:8px 42px 32px;">'
    )

    in_news = False
    in_holding = False
    for raw_line in lines[4:]:
        line = raw_line.strip()
        if not line:
            continue

        if _is_section_heading(line):
            in_news = False
            if in_holding:
                parts.append("</td></tr></table>")
                in_holding = False
            number, _, heading = line.partition(" / ")
            if not heading:
                number, heading = "", line
            number_html = (
                '<td width="42" valign="top" style="width:42px;padding:0 12px 0 0;color:#B99A62;font-family:Georgia,Times New Roman,serif;font-size:15px;">'
                + html.escape(number) + '</td>'
            ) if number else '<td width="12" style="width:12px;"></td>'
            parts.append(
                '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:27px;border-bottom:1px solid #DFE4EA;"><tr>'
                + number_html
                + '<td class="section-title" style="padding:0 0 10px 0;color:#142741;font-size:17px;line-height:1.4;font-weight:800;">'
                + html.escape(heading)
                + '<div style="width:48px;height:2px;background:#B99A62;margin-top:10px;"></div>'
                '</td></tr></table>'
            )
            continue

        if line.startswith("[极高重要性]") or line.startswith("[高重要性]") or line.startswith("[中等重要性]") or line.startswith("[一般重要性]"):
            in_news = True
            label = line.split("]", 1)[0] + "]"
            tone = "#A43B3B" if "极高" in label else "#956820" if "高" in label else "#66778A"
            bg = "#F8EDED" if "极高" in label else "#FAF3E7" if "高" in label else "#F4F6F8"
            parts.append(
                '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:14px 0 0;border:1px solid #E5E8EC;"><tr><td style="padding:12px 15px;background:#FCFCFB;">'
                '<span style="display:inline-block;padding:3px 7px;border-left:2px solid ' + tone + ';background:' + bg + ';color:' + tone + ';font-size:9px;font-weight:800;letter-spacing:1px;">'
                + html.escape(label) + '</span><span style="margin-left:8px;color:#6D7888;font-size:10px;">' + _linkify(line.split("]",1)[1].strip()) + '</span>'
                '</td></tr></table>'
            )
            continue

        if re.match(r"^(HSAI|RR\.L|TME|BBAI|RXRX|NIO) \| ", line):
            if in_holding:
                parts.append("</td></tr></table>")
            in_holding = True
            in_news = False
            parts.append(
                '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:14px 0 0;border-top:2px solid #B99A62;border-bottom:1px solid #E5E8EC;background:#FBFCFD;"><tr><td style="padding:12px 15px 6px;color:#172B46;font-size:13px;font-weight:800;">'
                + _linkify(line)
                + '</td></tr><tr><td style="padding:3px 15px 12px;color:#4B5A6C;font-size:12px;line-height:1.7;">'
            )
            continue

        if in_holding and line.startswith(("价格 / 成交量：", "评估：")):
            parts.append('<div style="margin-top:5px;font-size:12px;line-height:1.7;color:#46566C;">' + _linkify(line) + '</div>')
            continue
        if in_holding:
            # Keep the current holding visually grouped while preserving every source line.
            parts.append('<div style="padding:3px 0;color:#46566C;font-size:12px;line-height:1.7;">' + _linkify(line) + '</div>')
            continue

        if line.startswith("新闻标题："):
            parts.append('<div style="margin:8px 0 5px;color:#172B46;font-size:14px;line-height:1.55;font-weight:800;">' + _linkify(line) + '</div>')
            continue
        if line.startswith(("发生了什么：", "为什么发生：", "为什么重要：", "潜在市场影响：", "对投资组合的影响：")):
            label, _, content = line.partition("：")
            parts.append('<div style="margin:5px 0;color:#445468;font-size:12px;line-height:1.75;"><strong style="color:#1D314D;">' + html.escape(label) + '：</strong>' + _linkify(content) + '</div>')
            continue

        if line.startswith(("来源：", "阅读原文：")):
            parts.append('<div style="margin:8px 0 5px;color:#748093;font-size:10px;line-height:1.6;">' + _linkify(line) + '</div>')
            continue

        if line.startswith(("未发现高置信度机会", "NO HIGH-CONVICTION")):
            parts.append('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0;background:#F5F7F9;border-left:2px solid #426B9C;"><tr><td style="padding:12px 14px;color:#35475D;font-size:12px;line-height:1.7;">' + _linkify(line) + '</td></tr></table>')
            continue

        if line.startswith(("整体市场判断：", "判断依据：", "研究置信度：", "条件触发价", "止损参考价", "目标参考价", "风险收益比", "置信度：")):
            parts.append('<div style="padding:4px 0;color:#3F5064;font-size:12px;line-height:1.7;">' + _linkify(line) + '</div>')
            continue

        if re.match(r"^(BULLISH|BASE CASE|BEARISH)：", line):
            signal = line.split("：",1)[0]
            color = "#167A59" if signal == "BULLISH" else "#B74C4C" if signal == "BEARISH" else "#426B9C"
            parts.append('<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin:7px 0;border:1px solid #E0E5EA;"><tr><td style="width:95px;padding:11px 12px;color:' + color + ';font-size:10px;font-weight:900;letter-spacing:.6px;">' + html.escape(signal) + '</td><td style="padding:11px 12px;color:#46566C;font-size:12px;line-height:1.7;">' + _linkify(line[len(signal)+1:]) + '</td></tr></table>')
            continue

        if line.startswith(("核心关注：", "持续观察：", "避免事项：")):
            label, _, content = line.partition("：")
            parts.append('<div style="margin:7px 0;color:#46566C;font-size:12px;line-height:1.75;"><strong style="color:#1D314D;">' + html.escape(label) + '：</strong>' + _linkify(content) + '</div>')
            continue

        parts.append('<div style="padding:3px 0;color:#46566C;font-size:12px;line-height:1.75;">' + _linkify(line) + '</div>')

    if in_holding:
        parts.append("</td></tr></table>")

    parts.append(
        '</td></tr><tr><td class="mail-pad" style="padding:17px 42px;background:#F5F6F7;border-top:1px solid #E2E6EA;color:#748093;font-size:10px;line-height:1.7;">'
        '研究辅助信息 · 数据状态、更新时间和局限以报告中标注为准。此邮件为 Advisory Only，不自动执行交易。'
        '</td></tr></table></td></tr></table></body></html>'
    )
    return "".join(parts)
