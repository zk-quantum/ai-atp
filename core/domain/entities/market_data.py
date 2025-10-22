"""Market Data Entity - Real-time and historical market data"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime
from decimal import Decimal


@dataclass
class OHLCV:
    """OHLCV (Open, High, Low, Close, Volume) candlestick data"""

    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal

    def __post_init__(self):
        """Validate OHLCV data"""
        if self.high < self.low:
            raise ValueError("High must be >= Low")
        if self.high < self.open or self.high < self.close:
            raise ValueError("High must be highest price")
        if self.low > self.open or self.low > self.close:
            raise ValueError("Low must be lowest price")
        if self.volume < 0:
            raise ValueError("Volume must be non-negative")


@dataclass
class MarketData:
    """
    Real-time market data for a symbol.

    Supports multi-asset classes: stocks, forex, crypto, derivatives
    """

    symbol: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)

    # Price data
    bid: Optional[Decimal] = None
    ask: Optional[Decimal] = None
    last_price: Decimal = Decimal("0")
    volume: Decimal = Decimal("0")

    # Market depth
    bid_size: Optional[Decimal] = None
    ask_size: Optional[Decimal] = None

    # Daily statistics
    open: Optional[Decimal] = None
    high: Optional[Decimal] = None
    low: Optional[Decimal] = None
    previous_close: Optional[Decimal] = None

    # Exchange info
    exchange: Optional[str] = None
    data_source: str = "unknown"  # Bloomberg, Quandl, etc.

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate market data"""
        if not self.symbol:
            raise ValueError("Symbol is required")
        if self.last_price < 0:
            raise ValueError("Price must be non-negative")

    def spread(self) -> Optional[Decimal]:
        """Calculate bid-ask spread"""
        if not self.bid or not self.ask:
            return None
        return self.ask - self.bid

    def spread_percent(self) -> Optional[float]:
        """Calculate spread as percentage of mid price"""
        spread = self.spread()
        if not spread or not self.bid or not self.ask:
            return None
        mid = (self.bid + self.ask) / 2
        if mid == 0:
            return None
        return float(spread / mid * 100)

    def daily_change_percent(self) -> Optional[float]:
        """Calculate daily price change percentage"""
        if not self.previous_close or self.previous_close == 0:
            return None
        return float((self.last_price - self.previous_close) / self.previous_close * 100)

    def is_stale(self, max_age_seconds: int = 60) -> bool:
        """Check if data is stale (older than max_age_seconds)"""
        age = (datetime.utcnow() - self.timestamp).total_seconds()
        return age > max_age_seconds
