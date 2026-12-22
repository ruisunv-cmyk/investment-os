from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re

from alpaca.data.historical.news import NewsClient
from alpaca.data.requests import NewsRequest


POSITIVE_TERMS = {
    "beat", "beats", "beating", "upgrade", "upgraded", "raises", "raised",
    "growth", "surge", "surges", "profit", "profits", "strong", "approval",
    "approved", "partnership", "dividend", "buyback", "outperform", "record",
}
NEGATIVE_TERMS = {
    "miss", "misses", "missed", "downgrade", "downgraded", "cuts", "cut",
    "loss", "losses", "weak", "decline", "declines", "fall", "falls", "drop",
    "drops", "plunge", "plunges", "layoffs", "warning", "delay", "delayed",
    "recall", "lawsuit", "investigation", "fraud", "bankruptcy", "default",
    "breach",
}
HIGH_RISK_TERMS = {
    "lawsuit", "investigation", "fraud", "bankruptcy", "default", "breach",
    "recall", "probe", "sec", "subpoena", "delisting", "halted",
}


def score_headline(headline: str, summary: str = "") -> dict[str, object]:
    """Transparent keyword heuristic, not a trained financial NLP model."""
    text = f"{headline} {summary}".lower()
    words = set(re.findall(r"[a-z]+", text))
    positive = len(words & POSITIVE_TERMS)
    negative = len(words & NEGATIVE_TERMS)
    if positive > negative:
        sentiment = "POSITIVE"
    elif negative > positive:
        sentiment = "NEGATIVE"
    else:
        sentiment = "NEUTRAL"

    high_risk = sorted(words & HIGH_RISK_TERMS)
    if high_risk:
        risk_level = "HIGH"
    elif negative >= 2:
        risk_level = "WATCH"
    else:
        risk_level = "NORMAL"

    return {
        "sentiment": sentiment,
        "risk_level": risk_level,
        "keyword_score": positive - negative,
        "risk_terms": high_risk,
    }


def fetch_latest_news(
    api_key: str,
    secret: str,
    symbols: tuple[str, ...],
    lookback_hours: int = 24,
    limit: int = 50,
) -> list[dict[str, object]]:
    if not symbols:
        return []
    client = NewsClient(api_key=api_key, secret_key=secret)
    now = datetime.now(timezone.utc)
    request = NewsRequest(
        symbols=",".join(symbols),
        start=now - timedelta(hours=lookback_hours),
        end=now,
        limit=limit,
        sort="desc",
        include_content=True,
    )
    response = client.get_news(request)
    frame = response.df
    if frame is None or frame.empty:
        return []

    articles: list[dict[str, object]] = []
    seen: set[str] = set()
    for row in frame.to_dict(orient="records"):
        headline = str(row.get("headline") or "").strip()
        if not headline:
            continue
        article_url = str(row.get("url") or "")
        identity = article_url or f"{headline}:{row.get('created_at')}"
        if identity in seen:
            continue
        seen.add(identity)

        summary = str(row.get("summary") or "")
        scored = score_headline(headline, summary)
        related = row.get("symbols") or []
        if isinstance(related, str):
            related = [s.strip() for s in related.split(",") if s.strip()]
        articles.append({
            "headline": headline,
            "summary": summary,
            "symbols": list(related),
            "source": str(row.get("source") or "Alpaca News"),
            "created_at": str(row.get("created_at") or ""),
            "url": article_url,
            **scored,
        })
    return articles
