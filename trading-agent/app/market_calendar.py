from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas_market_calendars as market_calendars


NEW_YORK = ZoneInfo("America/New_York")


def get_nyse_session(day: date) -> dict[str, datetime] | None:
    """Return official NYSE open/close timestamps in New York time."""
    calendar = market_calendars.get_calendar("NYSE")
    schedule = calendar.schedule(start_date=day, end_date=day)
    if schedule.empty:
        return None
    row = schedule.iloc[0]
    return {
        "open": row["market_open"].to_pydatetime().astimezone(NEW_YORK),
        "close": row["market_close"].to_pydatetime().astimezone(NEW_YORK),
    }


def is_nyse_trading_day(day: date) -> bool:
    return get_nyse_session(day) is not None


def is_in_scheduled_report_window(
    report_mode: str,
    now: datetime | None = None,
) -> tuple[bool, str]:
    """Guard scheduled sends against holidays and the wrong close-time trigger.

    Pre-market: 60–105 minutes before the regular open.
    Post-market: 30–65 minutes after the official close, including early closes.
    """
    current = (now or datetime.now(NEW_YORK)).astimezone(NEW_YORK)
    session = get_nyse_session(current.date())
    if session is None:
        return False, "NYSE is closed today."

    mode = report_mode.upper()
    if mode == "PRE_MARKET":
        minutes_before_open = (session["open"] - current).total_seconds() / 60
        if 60 <= minutes_before_open <= 105:
            return True, "Pre-market send window."
        return False, "Outside the pre-market send window."

    if mode == "POST_MARKET":
        minutes_after_close = (current - session["close"]).total_seconds() / 60
        if 30 <= minutes_after_close <= 65:
            return True, "Post-market send window."
        return False, "Outside the post-market send window."

    return False, "Unsupported report mode."
