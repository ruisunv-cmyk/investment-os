from __future__ import annotations

import pandas as pd
from .indicators import atr, ema, macd, rsi


def analyze(symbol: str, frame: pd.DataFrame) -> dict[str, object]:
    if frame.empty or len(frame) < 35:
        return {"symbol": symbol, "signal": "INSUFFICIENT_DATA", "notes": ["At least 35 daily bars are required."]}
    close = frame["close"].astype(float)
    rsi_now = float(rsi(close).iloc[-1])
    macd_line, macd_signal, macd_hist = macd(close)
    ema20, ema50 = float(ema(close, 20).iloc[-1]), float(ema(close, 50).iloc[-1])
    last, atr_now = float(close.iloc[-1]), float(atr(frame).iloc[-1])
    bullish = last > ema20 > ema50 and macd_line.iloc[-1] > macd_signal.iloc[-1] and 45 <= rsi_now <= 70
    bearish = last < ema20 < ema50 and macd_line.iloc[-1] < macd_signal.iloc[-1] and rsi_now < 55
    signal = "BULLISH_SETUP" if bullish else "BEARISH_SETUP" if bearish else "NO_CLEAR_SETUP"
    return {"symbol": symbol, "signal": signal, "price": last, "rsi": rsi_now, "atr": atr_now,
            "notes": [f"Close ${last:.2f}; EMA20 ${ema20:.2f}; EMA50 ${ema50:.2f}.",
                      f"RSI(14) {rsi_now:.1f}; MACD histogram {float(macd_hist.iloc[-1]):.4f}.",
                      f"ATR(14) ${atr_now:.2f}; volatility measure, not a guaranteed stop distance."]}
