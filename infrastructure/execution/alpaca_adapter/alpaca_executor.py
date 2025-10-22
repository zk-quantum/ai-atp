"""Alpaca Paper Trading Adapter Implementation

Alpaca Markets provides commission-free paper trading for testing strategies.

Features:
- Paper trading with simulated execution
- Real-time market data during market hours
- Full API compatibility with live trading
- No cost, unlimited testing

Setup:
1. Sign up at https://alpaca.markets/
2. Generate API keys for Paper Trading
3. Add keys to .env:
   ALPACA_API_KEY=your_paper_key
   ALPACA_SECRET_KEY=your_paper_secret
   ALPACA_BASE_URL=https://paper-api.alpaca.markets
"""

import os
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime
import asyncio
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderType
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame

from core.ports.execution import IOrderExecutor
from core.domain.entities import Trade, TradeDirection, TradeStatus


class AlpacaExecutor(IOrderExecutor):
    """
    Alpaca Markets paper trading implementation.

    Uses Alpaca's paper trading environment for risk-free strategy testing.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        paper: bool = True
    ):
        """
        Initialize Alpaca executor.

        Args:
            api_key: Alpaca API key (defaults to ALPACA_API_KEY env var)
            secret_key: Alpaca secret key (defaults to ALPACA_SECRET_KEY env var)
            paper: Use paper trading (True) or live trading (False)
        """
        self.api_key = api_key or os.getenv("ALPACA_API_KEY")
        self.secret_key = secret_key or os.getenv("ALPACA_SECRET_KEY")

        if not self.api_key or not self.secret_key:
            raise ValueError(
                "Alpaca API credentials not found. Set ALPACA_API_KEY and "
                "ALPACA_SECRET_KEY environment variables."
            )

        # Initialize trading client
        self.trading_client = TradingClient(
            self.api_key,
            self.secret_key,
            paper=paper
        )

        # Initialize data client
        self.data_client = StockHistoricalDataClient(
            self.api_key,
            self.secret_key
        )

        self.paper = paper
        self.venue = "Alpaca Paper" if paper else "Alpaca Live"

    async def execute_trade(self, trade: Trade) -> Trade:
        """
        Execute trade on Alpaca.

        Args:
            trade: Trade to execute

        Returns:
            Updated trade with execution details

        Raises:
            Exception: If execution fails
        """
        try:
            # Map trade direction to Alpaca side
            side = OrderSide.BUY if trade.direction == TradeDirection.BUY else OrderSide.SELL

            # Create market order (immediate execution at best price)
            order_request = MarketOrderRequest(
                symbol=trade.symbol,
                qty=float(trade.quantity),
                side=side,
                time_in_force=TimeInForce.DAY  # Cancel at market close if not filled
            )

            # Submit order (blocking call, run in thread pool)
            order = await asyncio.to_thread(
                self.trading_client.submit_order,
                order_request
            )

            # Update trade with order details
            trade.status = self._map_order_status(order.status)
            trade.order_id = str(order.id)
            trade.execution_venue = self.venue
            trade.submitted_at = datetime.utcnow()

            # If filled immediately, update fill details
            if order.filled_qty:
                trade.filled_quantity = Decimal(str(order.filled_qty))
                if order.filled_avg_price:
                    trade.average_fill_price = Decimal(str(order.filled_avg_price))
                if trade.status == TradeStatus.FILLED:
                    trade.filled_at = datetime.utcnow()

            return trade

        except Exception as e:
            # Mark trade as failed
            trade.status = TradeStatus.FAILED
            raise Exception(f"Alpaca execution failed: {str(e)}")

    async def cancel_trade(self, trade: Trade) -> Trade:
        """
        Cancel pending trade on Alpaca.

        Args:
            trade: Trade to cancel

        Returns:
            Updated trade with cancelled status

        Raises:
            Exception: If cancellation fails
        """
        if not trade.order_id:
            raise ValueError("Cannot cancel trade without order_id")

        try:
            # Cancel order
            await asyncio.to_thread(
                self.trading_client.cancel_order_by_id,
                trade.order_id
            )

            trade.status = TradeStatus.CANCELLED
            return trade

        except Exception as e:
            raise Exception(f"Alpaca cancellation failed: {str(e)}")

    async def get_order_status(self, order_id: str) -> Dict[str, Any]:
        """
        Get current order status from Alpaca.

        Args:
            order_id: Alpaca order ID

        Returns:
            Order status details
        """
        try:
            order = await asyncio.to_thread(
                self.trading_client.get_order_by_id,
                order_id
            )

            return {
                "order_id": str(order.id),
                "status": self._map_order_status(order.status).value,
                "symbol": order.symbol,
                "side": order.side.value,
                "quantity": float(order.qty),
                "filled_quantity": float(order.filled_qty or 0),
                "filled_avg_price": float(order.filled_avg_price) if order.filled_avg_price else None,
                "submitted_at": order.submitted_at,
                "filled_at": order.filled_at,
                "canceled_at": order.canceled_at,
                "failed_at": order.failed_at
            }

        except Exception as e:
            raise Exception(f"Failed to get order status: {str(e)}")

    async def update_trade_from_order(self, trade: Trade) -> Trade:
        """
        Update trade entity with latest order information from Alpaca.

        Args:
            trade: Trade to update

        Returns:
            Updated trade
        """
        if not trade.order_id:
            raise ValueError("Trade must have order_id to update from Alpaca")

        order_status = await self.get_order_status(trade.order_id)

        # Update trade fields
        trade.status = TradeStatus(order_status["status"])
        trade.filled_quantity = Decimal(str(order_status["filled_quantity"]))

        if order_status["filled_avg_price"]:
            trade.average_fill_price = Decimal(str(order_status["filled_avg_price"]))

        if order_status["filled_at"]:
            trade.filled_at = order_status["filled_at"]

        return trade

    async def get_account_info(self) -> Dict[str, Any]:
        """
        Get Alpaca account information.

        Returns:
            Account details including buying power, equity, etc.
        """
        try:
            account = await asyncio.to_thread(
                self.trading_client.get_account
            )

            return {
                "account_id": account.id,
                "cash": float(account.cash),
                "portfolio_value": float(account.portfolio_value),
                "buying_power": float(account.buying_power),
                "equity": float(account.equity),
                "last_equity": float(account.last_equity),
                "pattern_day_trader": account.pattern_day_trader,
                "trading_blocked": account.trading_blocked,
                "account_blocked": account.account_blocked,
                "created_at": account.created_at,
                "currency": account.currency
            }

        except Exception as e:
            raise Exception(f"Failed to get account info: {str(e)}")

    async def get_positions(self) -> List[Dict[str, Any]]:
        """
        Get all current positions from Alpaca.

        Returns:
            List of positions
        """
        try:
            positions = await asyncio.to_thread(
                self.trading_client.get_all_positions
            )

            return [
                {
                    "symbol": pos.symbol,
                    "quantity": float(pos.qty),
                    "market_value": float(pos.market_value),
                    "cost_basis": float(pos.cost_basis),
                    "unrealized_pl": float(pos.unrealized_pl),
                    "unrealized_plpc": float(pos.unrealized_plpc),
                    "current_price": float(pos.current_price),
                    "avg_entry_price": float(pos.avg_entry_price),
                    "side": pos.side
                }
                for pos in positions
            ]

        except Exception as e:
            raise Exception(f"Failed to get positions: {str(e)}")

    async def check_market_hours(self) -> Dict[str, Any]:
        """
        Check if market is currently open.

        Returns:
            Market hours information
        """
        try:
            clock = await asyncio.to_thread(
                self.trading_client.get_clock
            )

            return {
                "is_open": clock.is_open,
                "next_open": clock.next_open,
                "next_close": clock.next_close,
                "timestamp": clock.timestamp
            }

        except Exception as e:
            raise Exception(f"Failed to check market hours: {str(e)}")

    def _map_order_status(self, alpaca_status) -> TradeStatus:
        """
        Map Alpaca order status to our TradeStatus enum.

        Args:
            alpaca_status: Alpaca OrderStatus enum value

        Returns:
            TradeStatus enum value
        """
        # Alpaca order statuses:
        # - new: Order accepted but not yet filled
        # - partially_filled: Some shares filled
        # - filled: Order completely filled
        # - canceled: Order cancelled
        # - expired: Order expired (time in force reached)
        # - replaced: Order replaced by another
        # - pending_cancel: Cancellation pending
        # - pending_replace: Replacement pending
        # - rejected: Order rejected
        # - suspended: Trading suspended
        # - pending_new: Order pending acceptance

        status_map = {
            "new": TradeStatus.SUBMITTED,
            "pending_new": TradeStatus.PENDING,
            "accepted": TradeStatus.SUBMITTED,
            "partially_filled": TradeStatus.PARTIALLY_FILLED,
            "filled": TradeStatus.FILLED,
            "canceled": TradeStatus.CANCELLED,
            "expired": TradeStatus.CANCELLED,
            "rejected": TradeStatus.REJECTED,
            "suspended": TradeStatus.FAILED,
            "pending_cancel": TradeStatus.SUBMITTED,
            "pending_replace": TradeStatus.SUBMITTED,
            "replaced": TradeStatus.SUBMITTED
        }

        return status_map.get(alpaca_status, TradeStatus.FAILED)

    async def validate_trade(self, trade: Trade) -> tuple[bool, Optional[str]]:
        """
        Validate trade before execution.

        Args:
            trade: Trade to validate

        Returns:
            (is_valid, error_message)
        """
        try:
            # Check account status
            account = await self.get_account_info()

            if account["trading_blocked"] or account["account_blocked"]:
                return False, "Account is blocked from trading"

            # Check buying power for buy orders
            if trade.direction == TradeDirection.BUY:
                # Estimate cost
                estimated_cost = float(trade.quantity) * float(trade.entry_price or 0)

                if estimated_cost > account["buying_power"]:
                    return False, f"Insufficient buying power: ${account['buying_power']:.2f} < ${estimated_cost:.2f}"

            # Check market hours (optional - Alpaca allows after-hours trading)
            market_info = await self.check_market_hours()
            if not market_info["is_open"]:
                # Just a warning, not blocking
                pass

            return True, None

        except Exception as e:
            return False, f"Validation error: {str(e)}"
