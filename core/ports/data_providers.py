"""Data Provider Ports - Market and alternative data interfaces"""

from abc import ABC, abstractmethod
from typing import List, Optional
from datetime import datetime
from core.domain.entities import MarketData, OHLCV


class IMarketDataProvider(ABC):
    """
    Interface for market data providers (Bloomberg, Quandl, etc.)

    Real-time and historical market data retrieval.
    """

    @abstractmethod
    async def get_realtime_quote(self, symbol: str) -> Optional[MarketData]:
        """Get real-time quote for symbol"""
        pass

    @abstractmethod
    async def get_historical_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"  # 1m, 5m, 1h, 1d, etc.
    ) -> List[OHLCV]:
        """Get historical OHLCV data"""
        pass

    @abstractmethod
    async def subscribe_realtime(
        self,
        symbols: List[str],
        callback: callable
    ) -> None:
        """
        Subscribe to real-time data stream.

        Args:
            symbols: List of symbols to subscribe to
            callback: Function to call with MarketData updates
        """
        pass

    @abstractmethod
    async def unsubscribe(self, symbols: List[str]) -> None:
        """Unsubscribe from real-time data stream"""
        pass

    @abstractmethod
    async def search_symbols(self, query: str) -> List[str]:
        """Search for symbols by name or ticker"""
        pass


class IAlternativeDataProvider(ABC):
    """
    Interface for alternative data providers.

    Supports satellite imagery, social sentiment, etc.
    """

    @abstractmethod
    async def get_sentiment_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[dict]:
        """
        Get sentiment data from sources like X, news, etc.

        Returns list of sentiment scores with timestamps.
        """
        pass

    @abstractmethod
    async def get_satellite_data(
        self,
        location: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[dict]:
        """Get satellite imagery data for location"""
        pass

    @abstractmethod
    async def get_web_traffic(self, domain: str) -> dict:
        """Get web traffic estimates for domain"""
        pass
