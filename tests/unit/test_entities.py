"""
Unit Tests for Domain Entities

Demonstrates testing pattern for core business logic.
"""

import pytest
from datetime import datetime, timedelta
from decimal import Decimal
from core.domain.entities import (
    User, UserRole, Trade, TradeStatus, TradeDirection,
    Signal, SignalStrength, Portfolio, Position, MarketData
)


class TestUser:
    """Test User entity"""

    def test_create_valid_user(self):
        """User creation with valid data succeeds"""
        user = User(
            email="alex@hedgefund.com",
            name="Alex Portfolio Manager",
            role=UserRole.PORTFOLIO_MANAGER,
            risk_tolerance=0.7,
            max_position_size=50000.0
        )

        assert user.email == "alex@hedgefund.com"
        assert user.role == UserRole.PORTFOLIO_MANAGER
        assert user.risk_tolerance == 0.7
        assert user.is_active is True

    def test_invalid_risk_tolerance_raises_error(self):
        """Risk tolerance outside 0-1 range raises ValueError"""
        with pytest.raises(ValueError, match="Risk tolerance must be between"):
            User(
                email="test@test.com",
                risk_tolerance=1.5  # Invalid
            )

    def test_can_execute_trade_respects_limits(self):
        """Trade execution checks position limits"""
        user = User(
            email="test@test.com",
            max_position_size=10000.0
        )

        assert user.can_execute_trade(5000.0) is True
        assert user.can_execute_trade(15000.0) is False

    def test_inactive_user_cannot_trade(self):
        """Inactive users cannot execute trades"""
        user = User(
            email="test@test.com",
            is_active=False
        )

        assert user.can_execute_trade(1000.0) is False


class TestTrade:
    """Test Trade entity"""

    def test_create_valid_trade(self):
        """Trade creation with valid data succeeds"""
        trade = Trade(
            user_id="user123",
            symbol="AAPL",
            direction=TradeDirection.BUY,
            quantity=Decimal("100"),
            confidence_score=0.85
        )

        assert trade.symbol == "AAPL"
        assert trade.direction == TradeDirection.BUY
        assert trade.status == TradeStatus.PENDING

    def test_pnl_calculation_for_buy_trade(self):
        """P&L calculated correctly for buy trades"""
        trade = Trade(
            symbol="AAPL",
            direction=TradeDirection.BUY,
            quantity=Decimal("100"),
            average_fill_price=Decimal("150.00"),
            exit_price=Decimal("160.00"),
            filled_quantity=Decimal("100")
        )

        pnl = trade.calculate_pnl()
        assert pnl == Decimal("1000.00")  # (160 - 150) * 100

    def test_pnl_calculation_for_sell_trade(self):
        """P&L calculated correctly for sell trades"""
        trade = Trade(
            symbol="AAPL",
            direction=TradeDirection.SELL,
            quantity=Decimal("100"),
            average_fill_price=Decimal("150.00"),
            exit_price=Decimal("160.00"),
            filled_quantity=Decimal("100")
        )

        pnl = trade.calculate_pnl()
        assert pnl == Decimal("-1000.00")  # Negative for sell

    def test_latency_calculation(self):
        """Execution latency calculated in milliseconds"""
        now = datetime.utcnow()
        trade = Trade(
            symbol="AAPL",
            submitted_at=now,
            filled_at=now + timedelta(milliseconds=50)
        )

        latency = trade.latency_ms()
        assert latency == pytest.approx(50.0, rel=0.1)


class TestSignal:
    """Test Signal entity"""

    def test_create_signal_from_confidence(self):
        """Signal strength auto-classified from confidence"""
        weak = Signal.from_confidence(0.3, symbol="AAPL")
        assert weak.strength == SignalStrength.WEAK

        strong = Signal.from_confidence(0.95, symbol="AAPL")
        assert strong.strength == SignalStrength.VERY_STRONG

    def test_signal_expiration(self):
        """Expired signals detected correctly"""
        past = datetime.utcnow() - timedelta(hours=1)
        signal = Signal(
            symbol="AAPL",
            expires_at=past
        )

        assert signal.is_expired() is True

    def test_should_execute_checks_confidence(self):
        """Signal execution threshold enforced"""
        low_confidence = Signal(
            symbol="AAPL",
            confidence=0.5,
            direction="buy"
        )
        assert low_confidence.should_execute(risk_threshold=0.7) is False

        high_confidence = Signal(
            symbol="AAPL",
            confidence=0.9,
            direction="buy"
        )
        assert high_confidence.should_execute(risk_threshold=0.7) is True


class TestPortfolio:
    """Test Portfolio entity"""

    def test_add_position(self):
        """Adding position updates portfolio correctly"""
        portfolio = Portfolio(
            user_id="user123",
            cash_balance=Decimal("100000.00")
        )

        portfolio.add_position("AAPL", Decimal("100"), Decimal("150.00"))

        assert "AAPL" in portfolio.positions
        assert portfolio.positions["AAPL"].quantity == Decimal("100")
        assert portfolio.cash_balance == Decimal("85000.00")  # 100000 - 15000

    def test_average_cost_calculation(self):
        """Average cost calculated when adding to existing position"""
        portfolio = Portfolio(cash_balance=Decimal("100000.00"))

        # First purchase: 100 shares @ $150
        portfolio.add_position("AAPL", Decimal("100"), Decimal("150.00"))

        # Second purchase: 50 shares @ $160
        portfolio.add_position("AAPL", Decimal("50"), Decimal("160.00"))

        pos = portfolio.positions["AAPL"]
        assert pos.quantity == Decimal("150")
        # Average: (100*150 + 50*160) / 150 = 153.33
        assert pos.average_cost == pytest.approx(Decimal("153.33"), rel=0.01)

    def test_reduce_position(self):
        """Reducing position realizes P&L"""
        portfolio = Portfolio(cash_balance=Decimal("100000.00"))
        portfolio.add_position("AAPL", Decimal("100"), Decimal("150.00"))

        # Sell 50 shares @ $160 (profit)
        portfolio.reduce_position("AAPL", Decimal("50"), Decimal("160.00"))

        assert portfolio.positions["AAPL"].quantity == Decimal("50")
        assert portfolio.total_pnl == Decimal("500.00")  # (160-150) * 50

    def test_cannot_reduce_more_than_owned(self):
        """Cannot sell more shares than owned"""
        portfolio = Portfolio(cash_balance=Decimal("100000.00"))
        portfolio.add_position("AAPL", Decimal("100"), Decimal("150.00"))

        with pytest.raises(ValueError, match="Cannot sell"):
            portfolio.reduce_position("AAPL", Decimal("200"), Decimal("160.00"))


class TestMarketData:
    """Test MarketData entity"""

    def test_spread_calculation(self):
        """Bid-ask spread calculated correctly"""
        data = MarketData(
            symbol="AAPL",
            bid=Decimal("149.90"),
            ask=Decimal("150.10")
        )

        spread = data.spread()
        assert spread == Decimal("0.20")

        spread_pct = data.spread_percent()
        assert spread_pct == pytest.approx(0.133, rel=0.01)

    def test_daily_change_percent(self):
        """Daily change percentage calculated correctly"""
        data = MarketData(
            symbol="AAPL",
            last_price=Decimal("155.00"),
            previous_close=Decimal("150.00")
        )

        change = data.daily_change_percent()
        assert change == pytest.approx(3.333, rel=0.01)

    def test_stale_data_detection(self):
        """Stale data detected based on age"""
        old = MarketData(
            symbol="AAPL",
            timestamp=datetime.utcnow() - timedelta(minutes=5)
        )

        assert old.is_stale(max_age_seconds=60) is True  # 5 min > 60 sec

        recent = MarketData(
            symbol="AAPL",
            timestamp=datetime.utcnow() - timedelta(seconds=30)
        )

        assert recent.is_stale(max_age_seconds=60) is False


# Pytest configuration
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=core.domain.entities"])
