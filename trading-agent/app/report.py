from datetime import datetime, timezone


def render_report(results: list[dict[str, object]]) -> str:
    lines = ["US MARKET DAILY RESEARCH", f"Generated: {datetime.now(timezone.utc).isoformat()}", "",
             "ADVISORY ONLY — no orders are placed.", "Signals are observations, not forecasts or guarantees.", ""]
    for item in results:
        lines.append(f"{item['symbol']}: {item['signal']}")
        lines.extend(f"  - {note}" for note in item.get("notes", []))
        lines.append("")
    if not results:
        lines.append("No market data returned for the configured watchlist.")
    return "\n".join(lines)
