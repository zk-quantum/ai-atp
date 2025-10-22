"""
Domain Interfaces (Ports in Hexagonal Architecture)

These interfaces define contracts for external dependencies.
Infrastructure adapters must implement these interfaces.
"""

from .user_repository import IUserRepository
from .trade_repository import ITradeRepository
from .portfolio_repository import IPortfolioRepository
from .signal_repository import ISignalRepository

__all__ = [
    "IUserRepository",
    "ITradeRepository",
    "IPortfolioRepository",
    "ISignalRepository",
]
