"""Portfolio Repository Interface"""

from abc import ABC, abstractmethod
from typing import Optional, List
from core.domain.entities import Portfolio


class IPortfolioRepository(ABC):
    """
    Interface for portfolio persistence.

    Infrastructure adapters must implement this interface.
    """

    @abstractmethod
    async def find_by_id(self, portfolio_id: str) -> Optional[Portfolio]:
        """Find portfolio by ID"""
        pass

    @abstractmethod
    async def find_by_user(self, user_id: str) -> List[Portfolio]:
        """Find all portfolios for a user"""
        pass

    @abstractmethod
    async def save(self, portfolio: Portfolio) -> Portfolio:
        """Create or update portfolio"""
        pass

    @abstractmethod
    async def delete(self, portfolio_id: str) -> bool:
        """Delete portfolio"""
        pass

    @abstractmethod
    async def update_position_prices(self, portfolio_id: str) -> Portfolio:
        """Update current prices for all positions in portfolio"""
        pass
