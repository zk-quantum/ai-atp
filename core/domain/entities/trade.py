"""Trade Entity - Core trading operations"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
from datetime import datetime
from decimal import Decimal
import uuid


class TradeStatus(Enum):
    """Trade lifecycle states"""
    PENDING = "pending"
    SUBMITTED = "submitted"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    FAILED = "failed"


class TradeDirection(Enum):
    """Trade direction"""
    BUY = "buy"
    SELL = "sell"


@dataclass
class Trade:
    """
    Trade entity representing a single trade execution.

    Supports multi-asset classes: stocks, forex, crypto, derivatives
    """

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    symbol: str = ""
    direction: TradeDirection = TradeDirection.BUY

    # Quantities and pricing
    quantity: Decimal = Decimal("0")
    entry_price: Optional[Decimal] = None
    exit_price: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None

    # Execution details
    status: TradeStatus = TradeStatus.PENDING
    filled_quantity: Decimal = Decimal("0")
    average_fill_price: Optional[Decimal] = None

    # AI attribution
    signal_id: Optional[str] = None  # Reference to AI signal that triggered trade
    strategy_name: Optional[str] = None
    confidence_score: Optional[float] = None  # AI confidence 0.0-1.0

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None

    # Risk management
    risk_score: float = 0.0  # Calculated risk 0.0-1.0
    max_loss: Optional[Decimal] = None

    # Audit trail
    execution_venue: Optional[str] = None  # Alpaca, CCXT exchange, etc.
    order_id: Optional[str] = None  # External order ID

    def __post_init__(self):
        """Validate trade data"""
        if not self.symbol:
            raise ValueError("Symbol is required")
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.confidence_score and (self.confidence_score < 0 or self.confidence_score > 1.0):
            raise ValueError("Confidence score must be between 0.0 and 1.0")

    def calculate_pnl(self) -> Optional[Decimal]:
        """Calculate profit/loss if trade is filled"""
        if not self.average_fill_price or not self.exit_price:
            return None

        pnl = (self.exit_price - self.average_fill_price) * self.filled_quantity
        return pnl if self.direction == TradeDirection.BUY else -pnl

    def is_complete(self) -> bool:
        """Check if trade is in final state"""
        return self.status in {
            TradeStatus.FILLED,
            TradeStatus.CANCELLED,
            TradeStatus.REJECTED,
            TradeStatus.FAILED
        }

    def latency_ms(self) -> Optional[float]:
        """Calculate execution latency in milliseconds"""
        if not self.submitted_at or not self.filled_at:
            return None
        delta = self.filled_at - self.submitted_at
        return delta.total_seconds() * 1000
