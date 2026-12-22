from __future__ import annotations

import pandas as pd
from .indicators import atr, ema, macd, rsi


def analyze(symbol: str, frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty or len(frame) < 60:
        return {
            "symbol": symbol,
            "signal": "INSUFFICIENT_DATA",
            "notes": ["At least 60 daily bars are required for indicator warm-up."],
        }

    close = frame["close"].astype(float)
    recent_move = float(close.pct_change().tail(60).abs().max())
    if pd.notna(recent_move) and recent_move >= 0.50:
        return {
            "symbol": symbol,
            "signal": "DATA_QUALITY_WARNING",
            "notes": [
                "A price discontinuity of at least 50% appeared in the latest 60 sessions. "
                "Verify corporate actions and source bars before using technical signals."
            ],
        }

    rsi_now = float(rsi(close).iloc[-1])
    macd_line, macd_signal, macd_hist = macd(close)
    ema20 = float(ema(close, 20).iloc[-1])
    ema50 = float(ema(close, 50).iloc[-1])
    ema200 = float(ema(close, 200).iloc[-1]) if len(close) >= 200 else None
    last = float(close.iloc[-1])
    previous_close = float(close.iloc[-2])
    last_open = float(frame["open"].iloc[-1])
    last_high = float(frame["high"].iloc[-1])
    last_low = float(frame["low"].iloc[-1])
    atr_now = float(atr(frame).iloc[-1])
    histogram = float(macd_hist.iloc[-1])
    session_change_pct = ((last / previous_close) - 1.0) * 100.0 if previous_close else 0.0

    near_ema20 = abs(last / ema20 - 1.0) <= 0.0025 if ema20 > 0 else False
    near_ema50 = abs(last / ema50 - 1.0) <= 0.0025 if ema50 > 0 else False
    neutral_band = near_ema20 and near_ema50
    bullish = (
        not neutral_band
        and last > ema20 > ema50
        and macd_line.iloc[-1] > macd_signal.iloc[-1]
        and 45 <= rsi_now <= 70
    )
    bearish = (
        not neutral_band
        and last < ema20 < ema50
        and macd_line.iloc[-1] < macd_signal.iloc[-1]
        and rsi_now < 55
    )
    signal = "BULLISH_SETUP" if bullish else "BEARISH_SETUP" if bearish else "NO_CLEAR_SETUP"

    if near_ema20 and near_ema50:
        trend_reading = "AROUND_AVERAGES"
    elif last > ema20 and last > ema50:
        trend_reading = "ABOVE_BOTH"
    elif last < ema20 and last < ema50:
        trend_reading = "BELOW_BOTH"
    elif last > ema20 and last < ema50:
        trend_reading = "ABOVE_20_BELOW_50"
    elif last < ema20 and last > ema50:
        trend_reading = "BELOW_20_ABOVE_50"
    else:
        trend_reading = "AROUND_AVERAGES"

    if rsi_now < 30:
        rsi_reading = "VERY_WEAK"
    elif rsi_now < 45:
        rsi_reading = "WEAK"
    elif rsi_now <= 55:
        rsi_reading = "NEUTRAL"
    elif rsi_now < 70:
        rsi_reading = "STRONG"
    else:
        rsi_reading = "VERY_STRONG"

    trend_strength = max(0.0, (last / ema50 - 1.0) * 100.0)
    momentum_strength = max(0.0, histogram / atr_now) if atr_now > 0 else 0.0
    setup_score = trend_strength + momentum_strength

    return {
        "symbol": symbol,
        "signal": signal,
        "price": last,
        "previous_close": previous_close,
        "session_change_pct": session_change_pct,
        "session_open": last_open,
        "session_high": last_high,
        "session_low": last_low,
        "last_high": last_high,
        "ema20": ema20,
        "ema50": ema50,
        "ema200": ema200,
        "trend_reading": trend_reading,
        "rsi": rsi_now,
        "rsi_reading": rsi_reading,
        "macd_hist": histogram,
        "macd_reading": "POSITIVE" if histogram >= 0 else "NEGATIVE",
        "atr": atr_now,
        "atr_pct": (atr_now / last * 100.0) if last > 0 else 0.0,
        "setup_score": setup_score,
    }
