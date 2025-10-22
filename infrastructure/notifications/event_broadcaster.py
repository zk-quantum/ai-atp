"""Event Broadcasting Service for Real-Time WebSocket Notifications

Monitors application events and broadcasts them to connected WebSocket clients.
Automatically sends updates for:
- New trading signals
- Trade execution status changes
- Portfolio value updates
- Market data events
"""

from typing import Dict, Any, Optional
from datetime import datetime
from decimal import Decimal

from core.domain.entities import Signal, Trade, Portfolio
from presentation.websocket.connection_manager import manager


class EventBroadcaster:
    """
    Centralized event broadcasting service.

    Provides methods to broadcast different types of events to WebSocket clients.
    All methods are async and non-blocking to avoid impacting main application flow.
    """

    @staticmethod
    async def broadcast_new_signal(signal: Signal, user_id: Optional[str] = None):
        """
        Broadcast new trading signal to subscribers.

        Args:
            signal: Trading signal that was generated
            user_id: Optional - send only to specific user, otherwise broadcast to all
        """
        message = {
            "type": "signal",
            "data": {
                "id": str(signal.id),
                "symbol": signal.symbol,
                "direction": signal.direction,
                "strength": signal.strength.value,
                "confidence": float(signal.confidence),
                "target_entry": str(signal.target_entry) if signal.target_entry else None,
                "target_exit": str(signal.target_exit) if signal.target_exit else None,
                "stop_loss": str(signal.stop_loss) if signal.stop_loss else None,
                "explanation": signal.explanation,
                "model_name": signal.model_name,
                "generated_at": signal.generated_at.isoformat() if signal.generated_at else None
            },
            "timestamp": datetime.utcnow().isoformat()
        }

        try:
            if user_id:
                await manager.broadcast_to_channel(message, "signals", user_id=user_id)
            else:
                await manager.broadcast_to_channel(message, "signals")
        except Exception as e:
            # Log error but don't block main flow
            print(f"Error broadcasting signal: {e}")

    @staticmethod
    async def broadcast_trade_update(trade: Trade, user_id: str):
        """
        Broadcast trade execution update to user.

        Args:
            trade: Trade with updated status
            user_id: User who owns the trade
        """
        message = {
            "type": "trade_update",
            "data": {
                "trade_id": str(trade.id),
                "symbol": trade.symbol,
                "direction": trade.direction.value,
                "status": trade.status.value,
                "quantity": float(trade.quantity),
                "entry_price": str(trade.entry_price) if trade.entry_price else None,
                "filled_quantity": float(trade.filled_quantity) if trade.filled_quantity else 0,
                "average_fill_price": str(trade.average_fill_price) if trade.average_fill_price else None,
                "order_id": trade.order_id,
                "execution_venue": trade.execution_venue,
                "submitted_at": trade.submitted_at.isoformat() if trade.submitted_at else None,
                "filled_at": trade.filled_at.isoformat() if trade.filled_at else None
            },
            "timestamp": datetime.utcnow().isoformat()
        }

        try:
            await manager.broadcast_to_channel(message, "trades", user_id=user_id)
        except Exception as e:
            print(f"Error broadcasting trade update: {e}")

    @staticmethod
    async def broadcast_portfolio_update(portfolio: Portfolio, user_id: str):
        """
        Broadcast portfolio value update to user.

        Args:
            portfolio: Portfolio with updated values
            user_id: User who owns the portfolio
        """
        # Calculate position details
        positions_data = {}
        for symbol, position in portfolio.positions.items():
            positions_data[symbol] = {
                "quantity": float(position.quantity),
                "average_cost": str(position.average_cost),
                "current_price": str(position.current_price) if position.current_price else None,
                "unrealized_pnl": str(position.unrealized_pnl) if position.unrealized_pnl else None,
                "unrealized_pnl_percent": float(position.unrealized_pnl_percent) if position.unrealized_pnl_percent else None
            }

        message = {
            "type": "portfolio_update",
            "data": {
                "portfolio_id": str(portfolio.id),
                "name": portfolio.name,
                "total_value": str(portfolio.total_value),
                "cash_balance": str(portfolio.cash_balance),
                "invested_value": str(portfolio.invested_value),
                "total_pnl": str(portfolio.total_pnl) if portfolio.total_pnl else "0",
                "total_return_percent": float(portfolio.total_return_percent) if portfolio.total_return_percent else 0.0,
                "positions": positions_data,
                "updated_at": portfolio.updated_at.isoformat() if portfolio.updated_at else None
            },
            "timestamp": datetime.utcnow().isoformat()
        }

        try:
            await manager.broadcast_to_channel(message, "portfolio", user_id=user_id)
        except Exception as e:
            print(f"Error broadcasting portfolio update: {e}")

    @staticmethod
    async def broadcast_market_data(symbol: str, price: Decimal, volume: int):
        """
        Broadcast real-time market data update.

        Args:
            symbol: Stock symbol
            price: Current price
            volume: Trading volume
        """
        message = {
            "type": "market_data",
            "data": {
                "symbol": symbol,
                "price": str(price),
                "volume": volume,
                "timestamp": datetime.utcnow().isoformat()
            },
            "timestamp": datetime.utcnow().isoformat()
        }

        try:
            # Broadcast to all market_data channel subscribers
            await manager.broadcast_to_channel(message, "market_data")
        except Exception as e:
            print(f"Error broadcasting market data: {e}")

    @staticmethod
    async def broadcast_system_notification(
        notification_type: str,
        message_text: str,
        severity: str = "info",
        user_id: Optional[str] = None
    ):
        """
        Broadcast system notification to users.

        Args:
            notification_type: Type of notification (alert, warning, info, error)
            message_text: Notification message
            severity: Severity level (info, warning, error, critical)
            user_id: Optional - send to specific user only
        """
        message = {
            "type": "system_notification",
            "data": {
                "notification_type": notification_type,
                "message": message_text,
                "severity": severity
            },
            "timestamp": datetime.utcnow().isoformat()
        }

        try:
            if user_id:
                await manager.broadcast_to_user(message, user_id)
            else:
                await manager.broadcast_to_all(message)
        except Exception as e:
            print(f"Error broadcasting system notification: {e}")


# Global broadcaster instance
broadcaster = EventBroadcaster()
