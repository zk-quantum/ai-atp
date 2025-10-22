"""Portfolio Entity - Portfolio management and positions"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from datetime import datetime
from decimal import Decimal
import uuid


@dataclass
class Position:
    """Individual position in a security"""

    symbol: str = ""
    quantity: Decimal = Decimal("0")
    average_cost: Decimal = Decimal("0")
    current_price: Optional[Decimal] = None
    last_updated: datetime = field(default_factory=datetime.utcnow)

    def market_value(self) -> Optional[Decimal]:
        """Calculate current market value"""
        if not self.current_price:
            return None
        return self.quantity * self.current_price

    def unrealized_pnl(self) -> Optional[Decimal]:
        """Calculate unrealized profit/loss"""
        if not self.current_price:
            return None
        return (self.current_price - self.average_cost) * self.quantity

    def unrealized_pnl_percent(self) -> Optional[float]:
        """Calculate unrealized P&L as percentage"""
        if not self.current_price or self.average_cost == 0:
            return None
        return float((self.current_price - self.average_cost) / self.average_cost * 100)


@dataclass
class Portfolio:
    """
    Portfolio entity representing user's trading portfolio.

    Tracks positions, cash balance, and performance metrics.
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    name: str = "Default Portfolio"

    # Cash and positions
    cash_balance: Decimal = Decimal("100000.00")  # Starting with $100K
    positions: Dict[str, Position] = field(default_factory=dict)

    # Performance tracking
    total_value: Decimal = Decimal("100000.00")
    daily_pnl: Decimal = Decimal("0")
    total_pnl: Decimal = Decimal("0")

    # Risk metrics
    var_95: Optional[Decimal] = None  # Value at Risk (95% confidence)
    sharpe_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    last_updated: datetime = field(default_factory=datetime.utcnow)

    def add_position(self, symbol: str, quantity: Decimal, price: Decimal) -> None:
        """Add or update position"""
        if symbol in self.positions:
            # Update existing position (average cost calculation)
            pos = self.positions[symbol]
            total_cost = pos.average_cost * pos.quantity + price * quantity
            total_quantity = pos.quantity + quantity
            pos.average_cost = total_cost / total_quantity
            pos.quantity = total_quantity
            pos.last_updated = datetime.utcnow()
        else:
            # New position
            self.positions[symbol] = Position(
                symbol=symbol,
                quantity=quantity,
                average_cost=price,
                current_price=price
            )

        # Update cash balance
        self.cash_balance -= price * quantity
        self.last_updated = datetime.utcnow()

    def reduce_position(self, symbol: str, quantity: Decimal, price: Decimal) -> None:
        """Reduce or close position"""
        if symbol not in self.positions:
            raise ValueError(f"No position in {symbol}")

        pos = self.positions[symbol]
        if quantity > pos.quantity:
            raise ValueError(f"Cannot sell {quantity}, only have {pos.quantity}")

        # Realize P&L
        realized_pnl = (price - pos.average_cost) * quantity
        self.total_pnl += realized_pnl

        # Update position
        pos.quantity -= quantity
        if pos.quantity == 0:
            del self.positions[symbol]
        else:
            pos.last_updated = datetime.utcnow()

        # Update cash balance
        self.cash_balance += price * quantity
        self.last_updated = datetime.utcnow()

    def calculate_total_value(self) -> Decimal:
        """Calculate total portfolio value (cash + positions)"""
        positions_value = sum(
            pos.market_value() or Decimal("0")
            for pos in self.positions.values()
        )
        self.total_value = self.cash_balance + positions_value
        return self.total_value

    def get_allocation(self, symbol: str) -> float:
        """Get position allocation as percentage of total value"""
        if symbol not in self.positions:
            return 0.0
        pos = self.positions[symbol]
        market_value = pos.market_value()
        if not market_value or self.total_value == 0:
            return 0.0
        return float(market_value / self.total_value * 100)

    def can_afford(self, cost: Decimal) -> bool:
        """Check if portfolio has enough cash for purchase"""
        return self.cash_balance >= cost
