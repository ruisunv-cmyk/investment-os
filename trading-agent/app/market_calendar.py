from __future__ import annotations

from datetime import date

import pandas_market_calendars as market_calendars


def is_nyse_trading_day(day: date) -> bool:
    """Return True only when NYSE has a scheduled regular session on this date."""
    calendar = market_calendars.get_calendar("NYSE")
    sessions = calendar.schedule(start_date=day, end_date=day)
    return not sessions.empty
