"""
Yahoo Finance Market Data Adapter

Free alternative to Bloomberg/Quandl for development and testing.
Implements IMarketDataProvider port.
"""

from .yahoo_market_data import YahooFinanceAdapter

__all__ = ["YahooFinanceAdapter"]
