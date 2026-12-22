from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, StockLatestQuoteRequest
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


def get_latest_quotes(
    api_key: str,
    secret: str,
    symbols: tuple[str, ...],
) -> dict[str, dict[str, object]]:
    """Get latest IEX quotes; callers must inspect timestamps and availability."""
    if not symbols:
        return {}
    client = StockHistoricalDataClient(api_key, secret)
    request = StockLatestQuoteRequest(
        symbol_or_symbols=list(symbols),
        feed=DataFeed.IEX,
    )
    quotes = client.get_stock_latest_quote(request)
    output: dict[str, dict[str, object]] = {}
    for symbol, quote in quotes.items():
        bid = float(quote.bid_price or 0.0)
        ask = float(quote.ask_price or 0.0)
        midpoint = (bid + ask) / 2 if bid > 0 and ask > 0 else (ask or bid or None)
        timestamp = getattr(quote, "timestamp", None)
        output[symbol] = {
            "bid": bid or None,
            "ask": ask or None,
            "mid": midpoint,
            "timestamp": timestamp.isoformat() if timestamp else None,
            "feed": "IEX",
        }
    return output
