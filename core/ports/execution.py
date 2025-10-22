"""Execution Ports - Trade execution interfaces"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from decimal import Decimal
from core.domain.entities import Trade, TradeStatus


class IOrderExecutor(ABC):
    """
    Interface for order execution.

    Manages order lifecycle and execution across venues.
    """

    @abstractmethod
    async def submit_order(self, trade: Trade) -> Trade:
        """
        Submit order for execution.

        Returns updated Trade with order_id and submitted status.
        """
        pass

    @abstractmethod
    async def cancel_order(self, trade_id: str) -> Trade:
        """Cancel pending order"""
        pass

    @abstractmethod
    async def get_order_status(self, order_id: str) -> TradeStatus:
        """Get current order status"""
        pass

    @abstractmethod
    async def get_execution_report(self, trade_id: str) -> Dict[str, Any]:
        """
        Get detailed execution report.

        Returns fill prices, timestamps, slippage, etc.
        """
        pass


class IExchangeAdapter(ABC):
    """
    Interface for exchange connectivity.

    Implemented by Alpaca, CCXT adapters, etc.
    """

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to exchange"""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Close exchange connection"""
        pass

    @abstractmethod
    async def place_market_order(
        self,
        symbol: str,
        side: str,  # buy/sell
        quantity: Decimal
    ) -> Dict[str, Any]:
        """
        Place market order.

        Returns exchange order response.
        """
        pass

    @abstractmethod
    async def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        limit_price: Decimal
    ) -> Dict[str, Any]:
        """Place limit order"""
        pass

    @abstractmethod
    async def place_stop_loss_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        stop_price: Decimal
    ) -> Dict[str, Any]:
        """Place stop-loss order"""
        pass

    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """Cancel order by ID"""
        pass

    @abstractmethod
    async def get_order(self, order_id: str) -> Dict[str, Any]:
        """Get order details"""
        pass

    @abstractmethod
    async def get_account_info(self) -> Dict[str, Any]:
        """
        Get account information.

        Returns buying power, positions, etc.
        """
        pass

    @abstractmethod
    async def get_open_orders(self) -> List[Dict[str, Any]]:
        """Get all open orders"""
        pass

    @abstractmethod
    def get_exchange_name(self) -> str:
        """Get exchange name (Alpaca, Binance, etc.)"""
        pass
