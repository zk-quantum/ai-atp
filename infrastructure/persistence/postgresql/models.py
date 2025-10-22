"""SQLAlchemy ORM Models"""

from sqlalchemy import (
    Column, String, Float, Numeric, Boolean, DateTime, Enum,
    ForeignKey, JSON, Index, Text
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

Base = declarative_base()


class UserRoleEnum(str, enum.Enum):
    """User roles"""
    PORTFOLIO_MANAGER = "portfolio_manager"
    QUANT_DEVELOPER = "quant_developer"
    COMPLIANCE_OFFICER = "compliance_officer"
    ADMIN = "admin"


class TradeStatusEnum(str, enum.Enum):
    """Trade status"""
    PENDING = "pending"
    SUBMITTED = "submitted"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"
    FAILED = "failed"


class TradeDirectionEnum(str, enum.Enum):
    """Trade direction"""
    BUY = "buy"
    SELL = "sell"


class SignalStrengthEnum(str, enum.Enum):
    """Signal strength"""
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    VERY_STRONG = "very_strong"


class UserModel(Base):
    """User table"""
    __tablename__ = "users"

    id = Column(String, primary_key=True)
    email = Column(String, unique=True, nullable=False, index=True)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(Enum(UserRoleEnum), nullable=False, default=UserRoleEnum.PORTFOLIO_MANAGER)

    # Settings
    risk_tolerance = Column(Float, nullable=False, default=0.5)
    max_position_size = Column(Float, nullable=False, default=10000.0)
    enabled_strategies = Column(JSON, default=list)

    # Audit
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)

    # Relationships
    trades = relationship("TradeModel", back_populates="user", cascade="all, delete-orphan")
    portfolios = relationship("PortfolioModel", back_populates="user", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_user_email', 'email'),
        Index('idx_user_active', 'is_active'),
    )


class TradeModel(Base):
    """Trade table"""
    __tablename__ = "trades"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    symbol = Column(String, nullable=False, index=True)
    direction = Column(Enum(TradeDirectionEnum), nullable=False)

    # Quantities and pricing
    quantity = Column(Numeric(20, 8), nullable=False)
    entry_price = Column(Numeric(20, 8), nullable=True)
    exit_price = Column(Numeric(20, 8), nullable=True)
    stop_loss = Column(Numeric(20, 8), nullable=True)
    take_profit = Column(Numeric(20, 8), nullable=True)

    # Execution
    status = Column(Enum(TradeStatusEnum), nullable=False, default=TradeStatusEnum.PENDING, index=True)
    filled_quantity = Column(Numeric(20, 8), nullable=False, default=0)
    average_fill_price = Column(Numeric(20, 8), nullable=True)

    # AI attribution
    signal_id = Column(String, ForeignKey("signals.id"), nullable=True, index=True)
    strategy_name = Column(String, nullable=True)
    confidence_score = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    submitted_at = Column(DateTime, nullable=True)
    filled_at = Column(DateTime, nullable=True)

    # Risk and execution
    risk_score = Column(Float, nullable=False, default=0.0)
    max_loss = Column(Numeric(20, 8), nullable=True)
    execution_venue = Column(String, nullable=True)
    order_id = Column(String, nullable=True, index=True)

    # Relationships
    user = relationship("UserModel", back_populates="trades")
    signal = relationship("SignalModel", back_populates="trades")

    __table_args__ = (
        Index('idx_trade_user_symbol', 'user_id', 'symbol'),
        Index('idx_trade_status_created', 'status', 'created_at'),
        Index('idx_trade_signal', 'signal_id'),
    )


class PortfolioModel(Base):
    """Portfolio table"""
    __tablename__ = "portfolios"

    id = Column(String, primary_key=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String, nullable=False, default="Default Portfolio")

    # Cash and positions
    cash_balance = Column(Numeric(20, 2), nullable=False, default=100000.00)
    positions = Column(JSON, default=dict)  # {symbol: {quantity, avg_cost, ...}}

    # Performance
    total_value = Column(Numeric(20, 2), nullable=False, default=100000.00)
    daily_pnl = Column(Numeric(20, 2), nullable=False, default=0)
    total_pnl = Column(Numeric(20, 2), nullable=False, default=0)

    # Risk metrics
    var_95 = Column(Numeric(20, 2), nullable=True)
    sharpe_ratio = Column(Float, nullable=True)
    max_drawdown = Column(Float, nullable=True)

    # Timestamps
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    last_updated = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("UserModel", back_populates="portfolios")

    __table_args__ = (
        Index('idx_portfolio_user', 'user_id'),
    )


class SignalModel(Base):
    """Signal table"""
    __tablename__ = "signals"

    id = Column(String, primary_key=True)
    symbol = Column(String, nullable=False, index=True)

    # Signal details
    direction = Column(String, nullable=False)  # buy, sell, hold
    strength = Column(Enum(SignalStrengthEnum), nullable=False)
    confidence = Column(Float, nullable=False)

    # Price targets
    target_entry = Column(Numeric(20, 8), nullable=True)
    target_exit = Column(Numeric(20, 8), nullable=True)
    stop_loss = Column(Numeric(20, 8), nullable=True)

    # AI model attribution
    model_name = Column(String, nullable=False, default="unknown", index=True)
    model_version = Column(String, nullable=False, default="1.0.0")
    features_used = Column(JSON, default=list)

    # MoE metadata
    expert_id = Column(Integer, nullable=True)
    expert_activation = Column(Float, nullable=True)

    # Explainability (XAI)
    explanation = Column(Text, nullable=True)
    feature_importance = Column(JSON, default=dict)

    # Validation
    backtested_sharpe = Column(Float, nullable=True)
    historical_accuracy = Column(Float, nullable=True)

    # Timestamps
    generated_at = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    expires_at = Column(DateTime, nullable=True)

    # Metadata
    metadata = Column(JSON, default=dict)

    # Relationships
    trades = relationship("TradeModel", back_populates="signal")

    __table_args__ = (
        Index('idx_signal_symbol_generated', 'symbol', 'generated_at'),
        Index('idx_signal_model', 'model_name'),
        Index('idx_signal_confidence', 'confidence'),
    )
