from __future__ import annotations

from datetime import datetime, timezone
from urllib.parse import urlparse
import requests


GDELT_URL = "https://api.gdeltproject.org/api/v2/doc/doc"

GLOBAL_QUERY = (
    '("Federal Reserve" OR "interest rates" OR CPI OR inflation OR payrolls OR '
    'tariffs OR semiconductor OR "chip export" OR "China economy" OR '
    '"European Central Bank" OR "Bank of England" OR oil OR sanctions OR '
    'Ukraine OR "Middle East" OR "artificial intelligence" OR "data center" OR '
    'Treasury OR recession OR GDP OR "electric vehicle")'
)

CRITICAL_TERMS = {
    "emergency", "default", "invasion", "war", "attack", "bank failure",
    "emergency rate", "market halt", "capital controls",
}
HIGH_TERMS = {
    "federal reserve", "fed", "cpi", "inflation", "tariff", "sanction",
    "export restriction", "export control", "interest rate", "central bank",
    "earnings", "semiconductor", "chip", "oil supply", "recession",
    "stimulus", "acquisition", "investigation", "geopolitical",
}
MEDIUM_TERMS = {
    "artificial intelligence", "data center", "electric vehicle", "automotive",
    "defense", "treasury", "bond yield", "currency", "trade",
}


def _region(title: str, domain: str) -> str:
    text = f"{title} {domain}".lower()
    if any(x in text for x in ("china", "beijing", "yuan", "pboc", "renminbi")):
        return "China"
    if any(x in text for x in ("europe", "european central bank", "ecb", "eurozone", "france", "germany")):
        return "Europe"
    if any(x in text for x in ("uk ", "britain", "british", "england", "boe", "sterling")):
        return "UK"
    if any(x in text for x in ("ukraine", "russia", "middle east", "iran", "israel", "sanction", "war")):
        return "Geopolitics"
    if any(x in text for x in ("federal reserve", "u.s.", "united states", "washington", "treasury", "nasdaq")):
        return "United States"
    return "Global"


def _category(title: str) -> str:
    text = title.lower()
    if any(x in text for x in ("fed", "federal reserve", "inflation", "cpi", "interest rate", "central bank", "gdp", "jobs", "payroll")):
        return "Macro & central banks"
    if any(x in text for x in ("chip", "semiconductor", "nvidia", "artificial intelligence", "data center", "ai ")):
        return "Technology & AI"
    if any(x in text for x in ("tariff", "sanction", "war", "attack", "ukraine", "iran", "israel", "trade restriction")):
        return "Geopolitics & trade"
    if any(x in text for x in ("oil", "crude", "gold", "copper", "energy")):
        return "Commodities & energy"
    if any(x in text for x in ("electric vehicle", "automotive", "car maker", "nio")):
        return "Automotive"
    return "Global business"


def _importance(title: str) -> str:
    text = title.lower()
    if any(term in text for term in CRITICAL_TERMS):
        return "CRITICAL"
    if any(term in text for term in HIGH_TERMS):
        return "HIGH"
    if any(term in text for term in MEDIUM_TERMS):
        return "MEDIUM"
    return "LOW"


def _why_it_matters(category: str) -> str:
    explanations = {
        "Macro & central banks": (
            "Interest rates, inflation and growth expectations can change bond yields, "
            "equity valuations and the cost of capital."
        ),
        "Technology & AI": (
            "The development may affect semiconductor demand, AI infrastructure spending, "
            "competition and technology-sector valuations."
        ),
        "Geopolitics & trade": (
            "Trade restrictions, sanctions or conflict can change supply-chain costs, "
            "market access, energy prices and investor risk appetite."
        ),
        "Commodities & energy": (
            "Commodity-price changes can affect producers, transport costs, inflation "
            "expectations and energy-sensitive industries."
        ),
        "Automotive": (
            "Demand, pricing, regulation and competition can affect vehicle makers, "
            "battery supply chains and capital requirements."
        ),
        "Global business": (
            "The development may influence company expectations or investor sentiment; "
            "the original report should be checked before drawing a stronger conclusion."
        ),
    }
    return explanations.get(category, explanations["Global business"])


def fetch_global_news(lookback_hours: int = 24, limit: int = 50) -> list[dict[str, object]]:
    """Retrieve broad, timestamped headlines from GDELT; no API key required.

    GDELT headlines are discovery leads. The report does not invent article causes
    when a source excerpt is unavailable and always links to the original source.
    """
    params = {
        "query": GLOBAL_QUERY,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": min(max(limit, 1), 75),
        "timespan": f"{max(1, lookback_hours)}h",
        "sort": "DateDesc",
    }
    response = requests.get(
        GDELT_URL,
        params=params,
        timeout=25,
        headers={"User-Agent": "InvestmentOS/1.0 (personal market research)"},
    )
    response.raise_for_status()
    payload = response.json()
    raw_articles = payload.get("articles", []) if isinstance(payload, dict) else []

    output: list[dict[str, object]] = []
    seen: set[str] = set()
    for article in raw_articles:
        title = str(article.get("title") or "").strip()
        url = str(article.get("url") or "").strip()
        if not title or not url or url in seen:
            continue
        seen.add(url)
        domain = str(article.get("domain") or urlparse(url).netloc)
        category = _category(title)
        importance = _importance(title)
        if importance == "LOW":
            continue

        raw_time = str(article.get("seendate") or "")
        published_at = ""
        if raw_time:
            try:
                published_at = datetime.strptime(raw_time, "%Y%m%dT%H%M%SZ").replace(
                    tzinfo=timezone.utc
                ).isoformat()
            except ValueError:
                published_at = raw_time

        output.append({
            "headline": title,
            "summary": "",
            "url": url,
            "source": domain,
            "created_at": published_at or "Publication time unavailable",
            "region": _region(title, domain),
            "category": category,
            "importance": importance,
            "what_happened": title,
            "why_happened": (
                "The headline alone does not establish the cause. Read the linked source "
                "for the full context; no cause is inferred here."
            ),
            "why_it_matters": _why_it_matters(category),
            "market_impact": (
                "Potential transmission channel: review the affected asset class and sector; "
                "direction and magnitude are not established by the headline alone."
            ),
            "portfolio_impact": (
                "Potentially relevant to holdings only where the company or its industry "
                "is directly exposed. Check the individual holding section below."
            ),
            "source_type": "GDELT indexed news",
        })

    rank = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    # Stable two-pass sort: importance first, newest publication within each tier.
    output.sort(key=lambda item: str(item["created_at"]), reverse=True)
    output.sort(key=lambda item: rank.get(str(item["importance"]), 9))
    return output[:limit]
