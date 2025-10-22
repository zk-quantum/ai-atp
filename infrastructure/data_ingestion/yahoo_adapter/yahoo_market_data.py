"""Yahoo Finance Market Data Adapter Implementation"""

from typing import List, Optional
from datetime import datetime, timedelta
from decimal import Decimal
import asyncio
import yfinance as yf
from core.ports.data_providers import IMarketDataProvider
from core.domain.entities import MarketData, OHLCV


class YahooFinanceAdapter(IMarketDataProvider):
    """
    Yahoo Finance implementation of IMarketDataProvider.

    Free alternative for development/testing. Limitations:
    - 15-20 minute delayed quotes (not real-time)
    - Rate limited (2000 requests/hour)
    - Best for backtesting, not live trading
    """

    def __init__(self):
        self.data_source = "Yahoo Finance"
        self._active_subscriptions: set = set()

    async def get_realtime_quote(self, symbol: str) -> Optional[MarketData]:
        """
        Get latest quote (note: 15-min delayed on Yahoo Finance Free).

        Args:
            symbol: Stock symbol (e.g., 'AAPL', 'MSFT')

        Returns:
            MarketData entity or None if symbol not found
        """
        try:
            # Run yfinance in thread pool (it's blocking)
            ticker = await asyncio.to_thread(yf.Ticker, symbol)
            info = await asyncio.to_thread(lambda: ticker.info)

            # Extract price data
            current_price = info.get("currentPrice") or info.get("regularMarketPrice")
            if not current_price:
                return None

            # Build MarketData entity
            market_data = MarketData(
                symbol=symbol,
                timestamp=datetime.utcnow(),
                last_price=Decimal(str(current_price)),
                volume=Decimal(str(info.get("volume", 0))),
                bid=Decimal(str(info.get("bid", current_price))),
                ask=Decimal(str(info.get("ask", current_price))),
                bid_size=Decimal(str(info.get("bidSize", 0))),
                ask_size=Decimal(str(info.get("askSize", 0))),
                open=Decimal(str(info.get("regularMarketOpen", current_price))),
                high=Decimal(str(info.get("dayHigh", current_price))),
                low=Decimal(str(info.get("dayLow", current_price))),
                previous_close=Decimal(str(info.get("previousClose", current_price))),
                exchange=info.get("exchange", "Unknown"),
                data_source=self.data_source,
                metadata={
                    "market_cap": info.get("marketCap"),
                    "currency": info.get("currency", "USD"),
                    "delayed_minutes": 15  # Yahoo Free is delayed
                }
            )

            return market_data

        except Exception as e:
            # Log error in production
            print(f"Error fetching quote for {symbol}: {e}")
            return None

    async def get_historical_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> List[OHLCV]:
        """
        Get historical OHLCV data.

        Args:
            symbol: Stock symbol
            start_date: Start of date range
            end_date: End of date range
            interval: Data interval (1m, 5m, 15m, 1h, 1d, 1wk, 1mo)

        Returns:
            List of OHLCV candlestick data
        """
        try:
            ticker = await asyncio.to_thread(yf.Ticker, symbol)

            # Download historical data
            hist = await asyncio.to_thread(
                ticker.history,
                start=start_date.strftime("%Y-%m-%d"),
                end=end_date.strftime("%Y-%m-%d"),
                interval=interval
            )

            if hist.empty:
                return []

            # Convert to OHLCV entities
            ohlcv_list = []
            for timestamp, row in hist.iterrows():
                ohlcv = OHLCV(
                    timestamp=timestamp.to_pydatetime(),
                    open=Decimal(str(row['Open'])),
                    high=Decimal(str(row['High'])),
                    low=Decimal(str(row['Low'])),
                    close=Decimal(str(row['Close'])),
                    volume=Decimal(str(row['Volume']))
                )
                ohlcv_list.append(ohlcv)

            return ohlcv_list

        except Exception as e:
            print(f"Error fetching historical data for {symbol}: {e}")
            return []

    async def subscribe_realtime(
        self,
        symbols: List[str],
        callback: callable
    ) -> None:
        """
        Simulate real-time subscription (Yahoo doesn't support WebSocket).

        Polls every 60 seconds for updated quotes.

        Args:
            symbols: List of symbols to track
            callback: Async function to call with MarketData updates
        """
        self._active_subscriptions.update(symbols)

        async def poll_loop():
            """Poll for updates every minute"""
            while symbols[0] in self._active_subscriptions:  # Check if still active
                for symbol in symbols:
                    if symbol not in self._active_subscriptions:
                        continue

                    data = await self.get_realtime_quote(symbol)
                    if data:
                        await callback(data)

                # Wait 60 seconds before next poll
                await asyncio.sleep(60)

        # Start polling in background
        asyncio.create_task(poll_loop())

    async def get_historical_data(
        self,
        symbol: str,
        days: int = 60
    ) -> List[MarketData]:
        """
        Get historical market data as MarketData entities.

        This is a convenience method for AI models that need historical
        price data in MarketData format (simpler than OHLCV).

        Args:
            symbol: Stock symbol
            days: Number of days of history to fetch

        Returns:
            List of MarketData entities (oldest to newest)
        """
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        # Get OHLCV data
        ohlcv_data = await self.get_historical_ohlcv(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            interval="1d"
        )

        if not ohlcv_data:
            return []

        # Convert OHLCV to MarketData
        market_data_list = []
        for ohlcv in ohlcv_data:
            market_data = MarketData(
                symbol=symbol,
                timestamp=ohlcv.timestamp,
                last_price=ohlcv.close,  # Use closing price as "last price"
                volume=ohlcv.volume,
                open=ohlcv.open,
                high=ohlcv.high,
                low=ohlcv.low,
                previous_close=None,  # Would need previous day's close
                data_source=self.data_source,
                metadata={
                    "ohlcv": True,
                    "interval": "1d"
                }
            )
            market_data_list.append(market_data)

        return market_data_list

    async def unsubscribe(self, symbols: List[str]) -> None:
        """
        Unsubscribe from symbols.

        Args:
            symbols: Symbols to unsubscribe
        """
        self._active_subscriptions.difference_update(symbols)

    async def search_symbols(self, query: str) -> List[str]:
        """
        Search for symbols (limited functionality in yfinance).

        Returns basic matches only.
        """
        # yfinance doesn't have built-in search
        # This is a placeholder - in production, use a proper search API
        common_symbols = [
            "AAPL", "MSFT", "GOOGL", "AMZN", "META",
            "TSLA", "NVDA", "AMD", "INTC", "NFLX"
        ]

        matches = [s for s in common_symbols if query.upper() in s]
        return matches[:10]  # Limit to 10 results


# Example usage
async def example_usage():
    """Demonstrate adapter usage"""
    adapter = YahooFinanceAdapter()

    # Get current quote
    quote = await adapter.get_realtime_quote("AAPL")
    if quote:
        print(f"AAPL: ${quote.last_price}")
        print(f"Daily change: {quote.daily_change_percent():.2f}%")

    # Get historical data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=30)
    historical = await adapter.get_historical_ohlcv(
        "AAPL",
        start_date,
        end_date,
        interval="1d"
    )
    print(f"Retrieved {len(historical)} days of historical data")

    # Subscribe to real-time updates
    async def on_update(data: MarketData):
        print(f"Update: {data.symbol} @ ${data.last_price}")

    await adapter.subscribe_realtime(["AAPL", "MSFT"], on_update)


if __name__ == "__main__":
    asyncio.run(example_usage())
