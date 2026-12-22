def position_size(entry_price: float, stop_price: float, risk_budget_usd: float, max_position_value_usd: float) -> int:
    """Calculate a whole-share size only; this function never places orders."""
    if entry_price <= 0 or risk_budget_usd <= 0 or max_position_value_usd <= 0:
        return 0
    per_share_risk = abs(entry_price - stop_price)
    if per_share_risk <= 0:
        return 0
    return max(0, min(int(risk_budget_usd // per_share_risk), int(max_position_value_usd // entry_price)))
