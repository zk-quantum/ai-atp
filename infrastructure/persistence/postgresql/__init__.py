"""
PostgreSQL Persistence Layer

SQLAlchemy models and repository implementations.
"""

from .models import Base, UserModel, TradeModel, PortfolioModel, SignalModel
from .database import Database, get_db
from .user_repository import PostgresUserRepository
from .trade_repository import PostgresTradeRepository
from .portfolio_repository import PostgresPortfolioRepository
from .signal_repository import PostgresSignalRepository

__all__ = [
    "Base",
    "UserModel",
    "TradeModel",
    "PortfolioModel",
    "SignalModel",
    "Database",
    "get_db",
    "PostgresUserRepository",
    "PostgresTradeRepository",
    "PostgresPortfolioRepository",
    "PostgresSignalRepository",
]
