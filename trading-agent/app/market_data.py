from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame


def get_daily_bars(
    api_key: str,
    secret: str,
    symbols: tuple[str, ...],
    lookback_days: int = 1095,
) -> dict[str, pd.DataFrame]:
    client = StockHistoricalDataClient(api_key, secret)
    end = datetime.now(timezone.utc)
    request = StockBarsRequest(
        symbol_or_symbols=list(symbols),
        timeframe=TimeFrame.Day,
        start=end - timedelta(days=lookback_days),
        end=end,
        feed=DataFeed.IEX,
        adjustment=Adjustment.ALL,
    )
    bars = client.get_stock_bars(request).df
    output: dict[str, pd.DataFrame] = {}
    if bars.empty:
        return output
    for symbol in symbols:
        try:
            frame = bars.xs(symbol, level="symbol").reset_index()
        except KeyError:
            continue
        output[symbol] = frame.rename(columns=str.lower)
    return output
