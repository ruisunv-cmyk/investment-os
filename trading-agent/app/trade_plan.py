from __future__ import annotations

from .risk import position_size


def build_trade_plans(
    results: list[dict[str, object]],
    news: list[dict[str, object]],
    daily_risk_budget_usd: float,
    max_position_value_usd: float,
    max_positions: int = 2,
) -> list[dict[str, object]]:
    """Create conditional long-only plans. This function never places orders."""
    blocked: set[str] = set()
    for article in news:
        if article.get("risk_level") == "HIGH":
            blocked.update(str(s).upper() for s in article.get("symbols", []))

    candidates = [
        item for item in results
        if item.get("signal") == "BULLISH_SETUP"
        and str(item.get("symbol", "")).upper() not in blocked
        and float(item.get("atr") or 0) > 0
        and float(item.get("last_high") or 0) > 0
    ]
    candidates.sort(key=lambda item: float(item.get("setup_score") or 0), reverse=True)
    candidates = candidates[:max_positions]
    if not candidates or daily_risk_budget_usd <= 0:
        return []

    risk_per_plan = daily_risk_budget_usd / len(candidates)
    plans: list[dict[str, object]] = []
    for item in candidates:
        symbol = str(item["symbol"]).upper()
        atr_value = float(item["atr"])
        entry = float(item["last_high"]) + (0.05 * atr_value)
        stop = entry - atr_value
        target = entry + (2.0 * atr_value)
        shares = position_size(entry, stop, risk_per_plan, max_position_value_usd)
        if shares <= 0:
            continue
        plans.append({
            "symbol": symbol,
            "entry_trigger": round(entry, 2),
            "stop": round(stop, 2),
            "target": round(target, 2),
            "shares": shares,
            "estimated_position_value": round(shares * entry, 2),
            "estimated_risk": round(shares * (entry - stop), 2),
            "reward_risk_ratio": 2.0,
            "risk_budget_allocated": round(risk_per_plan, 2),
            "condition": "Only consider after a confirmed move above the prior session high; do not chase a gap.",
            "news_risk_override": "No HIGH-risk Alpaca news flag was detected for this symbol in the lookback window.",
        })
    return plans
