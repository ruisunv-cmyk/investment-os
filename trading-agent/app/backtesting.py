from __future__ import annotations

import math
import pandas as pd

from .indicators import ema, macd, rsi, atr


def run_backtest(
    frame: pd.DataFrame,
    starting_cash: float = 10_000.0,
    risk_fraction: float = 0.005,
    max_position_fraction: float = 0.20,
    slippage_bps: float = 5.0,
) -> dict[str, object]:
    """Backtest a long-only EMA/MACD/RSI setup with next-session execution.

    Signals use only the prior completed session. Entries and signal exits use
    the next open. If both stop and target are touched in one daily bar, stop
    fills first. Adverse slippage applies on entries and exits. Dividends,
    commissions, and taxes are excluded from the P&L calculation.
    """
    required = {"open", "high", "low", "close"}
    if frame.empty or not required.issubset(set(frame.columns)):
        return {"status": "INSUFFICIENT_DATA", "trade_count": 0, "note": "OHLC data is missing."}

    data = frame.copy()
    data.columns = [str(c).lower() for c in data.columns]
    if "timestamp" in data.columns:
        data["timestamp"] = pd.to_datetime(data["timestamp"], utc=True, errors="coerce")
        data = data.sort_values("timestamp")
    for column in required:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data = data.dropna(subset=list(required)).reset_index(drop=True)

    if len(data) < 65:
        return {
            "status": "INSUFFICIENT_DATA",
            "trade_count": 0,
            "note": "At least 65 daily bars are required for the warm-up period.",
        }
    if starting_cash <= 0 or not 0 < risk_fraction <= 0.05 or not 0 < max_position_fraction <= 1:
        raise ValueError("Invalid backtest capital or risk parameters.")

    close = data["close"]
    largest_daily_move = float(close.pct_change().abs().max())
    if math.isfinite(largest_daily_move) and largest_daily_move >= 0.50:
        return {
            "status": "DATA_QUALITY_WARNING",
            "trade_count": 0,
            "note": "A close-to-close move of at least 50% was detected. Verify corporate-action adjustment and source bars before interpreting this backtest.",
            "largest_daily_move_pct": largest_daily_move * 100.0,
        }

    ema20 = ema(close, 20)
    ema50 = ema(close, 50)
    macd_line, macd_signal, _ = macd(close)
    rsi_values = rsi(close)
    atr_values = atr(data)
    bullish = (close > ema20) & (ema20 > ema50) & (macd_line > macd_signal) & rsi_values.between(45, 70)
    bearish = (close < ema20) & (ema20 < ema50) & (macd_line < macd_signal) & (rsi_values < 55)

    warmup = 50
    cash = float(starting_cash)
    slip = slippage_bps / 10_000.0
    position: dict[str, float | int] | None = None
    trades: list[dict[str, float | str]] = []
    equity_curve: list[float] = []

    def close_position(exit_price: float, reason: str) -> None:
        nonlocal cash, position
        assert position is not None
        qty = int(position["qty"])
        entry = float(position["entry"])
        pnl = qty * (exit_price - entry)
        cash += pnl
        trades.append({
            "pnl": pnl,
            "return_pct": ((exit_price / entry) - 1.0) * 100.0,
            "reason": reason,
        })
        position = None

    for i in range(warmup, len(data)):
        row = data.iloc[i]
        prior_bull = bool(bullish.iloc[i - 1])
        prior_bear = bool(bearish.iloc[i - 1])
        opened_or_closed_today = False

        if position is not None:
            stop = float(position["stop"])
            target = float(position["target"])
            open_price = float(row["open"])
            low_price = float(row["low"])
            high_price = float(row["high"])

            if open_price <= stop:
                close_position(open_price * (1.0 - slip), "stop_gap")
                opened_or_closed_today = True
            elif open_price >= target:
                close_position(target * (1.0 - slip), "target_gap")
                opened_or_closed_today = True
            elif prior_bear:
                close_position(open_price * (1.0 - slip), "bearish_signal")
                opened_or_closed_today = True
            elif low_price <= stop:
                close_position(stop * (1.0 - slip), "stop")
                opened_or_closed_today = True
            elif high_price >= target:
                close_position(target * (1.0 - slip), "target")
                opened_or_closed_today = True

        if position is None and prior_bull and not opened_or_closed_today:
            atr_prior = float(atr_values.iloc[i - 1])
            open_price = float(row["open"])
            if math.isfinite(atr_prior) and atr_prior > 0 and open_price > 0:
                entry = open_price * (1.0 + slip)
                stop = entry - atr_prior
                target = entry + 2.0 * atr_prior
                risk_budget = cash * risk_fraction
                notional_limit = cash * max_position_fraction
                qty_by_risk = int(risk_budget // atr_prior)
                qty_by_notional = int(notional_limit // entry)
                qty = max(0, min(qty_by_risk, qty_by_notional))
                if qty > 0:
                    position = {"qty": qty, "entry": entry, "stop": stop, "target": target}
                    if float(row["low"]) <= stop:
                        close_position(stop * (1.0 - slip), "same_day_stop")
                    elif float(row["high"]) >= target:
                        close_position(target * (1.0 - slip), "same_day_target")

        marked_equity = cash
        if position is not None:
            marked_equity += int(position["qty"]) * (float(row["close"]) - float(position["entry"]))
        equity_curve.append(marked_equity)

    if position is not None:
        close_position(float(data.iloc[-1]["close"]) * (1.0 - slip), "end_of_test")
        equity_curve[-1] = cash

    wins = [float(t["pnl"]) for t in trades if float(t["pnl"]) > 0]
    losses = [float(t["pnl"]) for t in trades if float(t["pnl"]) < 0]
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    profit_factor = gross_profit / gross_loss if gross_loss else (None if not gross_profit else "infinite")

    curve = pd.Series(equity_curve, dtype=float)
    max_drawdown_pct = abs(float((curve / curve.cummax() - 1.0).min())) * 100.0 if not curve.empty else 0.0

    # Compare against holding the same 20% initial notional over the exact test window.
    benchmark_entry = float(data.iloc[warmup]["open"]) * (1.0 + slip)
    benchmark_qty = int((starting_cash * max_position_fraction) // benchmark_entry) if benchmark_entry > 0 else 0
    benchmark_exit = float(data.iloc[-1]["close"]) * (1.0 - slip)
    benchmark_equity = starting_cash + benchmark_qty * (benchmark_exit - benchmark_entry)

    first_date = str(data.iloc[warmup]["timestamp"].date()) if "timestamp" in data.columns else f"index {warmup}"
    last_date = str(data.iloc[-1]["timestamp"].date()) if "timestamp" in data.columns else f"index {len(data) - 1}"

    return {
        "status": "OK",
        "trade_count": len(trades),
        "bar_count": len(data) - warmup,
        "start_date": first_date,
        "end_date": last_date,
        "win_rate_pct": (len(wins) / len(trades) * 100.0) if trades else 0.0,
        "profit_factor": round(profit_factor, 2) if isinstance(profit_factor, float) else profit_factor,
        "total_return_pct": ((cash / starting_cash) - 1.0) * 100.0,
        "benchmark_return_pct": ((benchmark_equity / starting_cash) - 1.0) * 100.0,
        "max_drawdown_pct": max_drawdown_pct,
        "average_trade_pct": (sum(float(t["return_pct"]) for t in trades) / len(trades)) if trades else 0.0,
        "ending_equity": cash,
        "slippage_bps_per_side": slippage_bps,
        "note": "Long-only; prior-close signal, next-open execution; stop checked before target. Same 20% starting-notional buy-and-hold benchmark. Split/dividend adjusted IEX bars requested; no dividends, taxes, or commissions in fills.",
    }
