"""Trade Repository Interface"""

from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime
from core.domain.entities import Trade, TradeStatus


class ITradeRepository(ABC):
    """
    Interface for trade persistence.

    Infrastructure adapters must implement this interface.
    """

    @abstractmethod
    async def find_by_id(self, trade_id: str) -> Optional[Trade]:
        """Find trade by ID"""
        pass

    @abstractmethod
    async def find_by_user(
        self,
        user_id: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Trade]:
        """Find all trades for a user"""
        pass

    @abstractmethod
    async def find_by_status(
        self,
        status: TradeStatus,
        skip: int = 0,
        limit: int = 100
    ) -> List[Trade]:
        """Find trades by status"""
        pass

    @abstractmethod
    async def find_by_symbol(
        self,
        symbol: str,
        skip: int = 0,
        limit: int = 100
    ) -> List[Trade]:
        """Find trades for a specific symbol"""
        pass

    @abstractmethod
    async def find_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        user_id: Optional[str] = None
    ) -> List[Trade]:
        """Find trades within date range"""
        pass

    @abstractmethod
    async def save(self, trade: Trade) -> Trade:
        """Create or update trade"""
        pass

    @abstractmethod
    async def delete(self, trade_id: str) -> bool:
        """Delete trade"""
        pass

    @abstractmethod
    async def get_pending_trades(self) -> List[Trade]:
        """Get all pending trades for execution"""
        pass
