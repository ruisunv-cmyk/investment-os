"""User-specific portfolio and research universe configuration.

The long-term portfolio is deliberately separate from the short-term trading account.
No position sizes, cost bases, or realised P&L are assumed.
"""

HOLDINGS = [
    {
        "symbol": "HSAI",
        "company": "Hesai Group",
        "market": "NASDAQ",
        "region": "US",
        "currency": "USD",
        "sector": "LiDAR / autonomous driving",
        "data_available_via_alpaca": True,
    },
    {
        "symbol": "RR.L",
        "company": "Rolls-Royce Holdings",
        "market": "London Stock Exchange",
        "region": "UK",
        "currency": "GBP",
        "sector": "Aerospace / defense / energy",
        "data_available_via_alpaca": False,
    },
    {
        "symbol": "TME",
        "company": "Tencent Music Entertainment",
        "market": "NYSE",
        "region": "US",
        "currency": "USD",
        "sector": "Digital entertainment / technology",
        "data_available_via_alpaca": True,
    },
    {
        "symbol": "BBAI",
        "company": "BigBear.ai",
        "market": "NYSE",
        "region": "US",
        "currency": "USD",
        "sector": "AI / government technology",
        "data_available_via_alpaca": True,
    },
    {
        "symbol": "RXRX",
        "company": "Recursion Pharmaceuticals",
        "market": "NASDAQ",
        "region": "US",
        "currency": "USD",
        "sector": "AI / biotechnology",
        "data_available_via_alpaca": True,
    },
    {
        "symbol": "NIO",
        "company": "NIO Inc.",
        "market": "NYSE",
        "region": "US",
        "currency": "USD",
        "sector": "Electric vehicles / automotive",
        "data_available_via_alpaca": True,
    },
]

HOLDING_BY_SYMBOL = {item["symbol"]: item for item in HOLDINGS}
US_HOLDING_SYMBOLS = tuple(
    item["symbol"] for item in HOLDINGS if item["data_available_via_alpaca"]
)
NON_US_HOLDINGS = tuple(
    item for item in HOLDINGS if not item["data_available_via_alpaca"]
)

# Tradable ETFs are labelled as proxies, never as the underlying index/asset itself.
MARKET_PROXIES = {
    "SPY": "S&P 500 ETF proxy",
    "QQQ": "Nasdaq-100 ETF proxy",
    "DIA": "Dow Jones 30 ETF proxy",
    "IWM": "Russell 2000 ETF proxy",
    "GLD": "Gold ETF proxy",
    "USO": "Crude oil ETF proxy",
    "TLT": "Long-duration US Treasury ETF price proxy",
    "UUP": "US dollar ETF proxy",
}

# A curated, liquid cross-sector watchlist, not a claim to scan every US listing.
OPPORTUNITY_UNIVERSE = (
    "NVDA", "AMD", "TSM", "AVGO", "MSFT", "GOOGL", "AMZN",
    "META", "AAPL", "JPM", "LLY", "XOM", "CAT",
)

US_RESEARCH_SYMBOLS = tuple(dict.fromkeys(
    US_HOLDING_SYMBOLS
    + tuple(MARKET_PROXIES.keys())
    + OPPORTUNITY_UNIVERSE
))

TRADING_CAPITAL_CHF = 1000.0
TRADING_STYLE = "Balanced"
TRADING_ACCOUNT_TYPE = "Cash-only; no leverage; no margin"
