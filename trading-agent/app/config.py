from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

from .portfolio import US_RESEARCH_SYMBOLS

load_dotenv()


@dataclass(frozen=True)
class Settings:
    alpaca_key: str
    alpaca_secret: str
    resend_api_key: str
    email_to: str
    email_from: str
    watchlist: tuple[str, ...]
    risk_budget_usd: float
    max_position_value_usd: float
    trading_capital_chf: float

    @classmethod
    def from_env(cls) -> "Settings":
        configured = os.getenv("WATCHLIST", "")
        watchlist = (
            tuple(x.strip().upper() for x in configured.split(",") if x.strip())
            if configured.strip()
            else US_RESEARCH_SYMBOLS
        )
        return cls(
            alpaca_key=os.getenv("ALPACA_API_KEY_ID", ""),
            alpaca_secret=os.getenv("ALPACA_API_SECRET_KEY", ""),
            resend_api_key=os.getenv("RESEND_API_KEY", ""),
            email_to=os.getenv("EMAIL_TO", ""),
            email_from=os.getenv("EMAIL_FROM", ""),
            watchlist=watchlist,
            risk_budget_usd=float(os.getenv("RISK_BUDGET_USD", "10")),
            max_position_value_usd=float(os.getenv("MAX_POSITION_VALUE_USD", "250")),
            trading_capital_chf=float(os.getenv("TRADING_CAPITAL_CHF", "1000")),
        )

    def validate_market_data(self) -> None:
        if not self.alpaca_key or not self.alpaca_secret:
            raise RuntimeError("Missing Alpaca credentials. Configure environment variables.")
        if not self.watchlist:
            raise RuntimeError("WATCHLIST is empty.")
