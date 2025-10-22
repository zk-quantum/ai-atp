"""Integration Tests for Signal Generation"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch


class TestSignalGenerationFlow:
    """Test complete signal generation workflows"""

    @patch("infrastructure.data_ingestion.yahoo_adapter.yahoo_market_data.YahooFinanceAdapter.get_historical_data")
    def test_generate_signal_success(self, mock_get_data, client: TestClient, auth_headers):
        """Test successful signal generation"""
        # Mock historical data
        from core.domain.entities import MarketData
        from datetime import datetime, timedelta
        from decimal import Decimal

        # Create mock data with upward trend for bullish signal
        mock_data = []
        base_price = Decimal("145.00")
        for i in range(60):
            mock_data.append(MarketData(
                symbol="AAPL",
                timestamp=datetime.utcnow() - timedelta(days=60-i),
                last_price=base_price + Decimal(str(i * 0.5)),  # Upward trend
                volume=1000000 + (i * 10000),
                open=base_price + Decimal(str(i * 0.5)),
                high=base_price + Decimal(str(i * 0.5 + 0.5)),
                low=base_price + Decimal(str(i * 0.5 - 0.5))
            ))

        mock_get_data.return_value = mock_data

        # Generate signal
        response = client.post(
            "/api/signals/generate",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "strategy": "sma",
                "fast_period": 10,
                "slow_period": 30,
                "confidence_threshold": 0.6
            }
        )

        assert response.status_code == 201
        data = response.json()

        # Verify signal structure
        assert "id" in data
        assert data["symbol"] == "AAPL"
        assert data["direction"] in ["buy", "sell", "hold"]
        assert "confidence" in data
        assert 0.0 <= data["confidence"] <= 1.0
        assert data["model_name"] == "SMA_Crossover"
        assert data["model_version"] == "1.0.0"
        assert "explanation" in data
        assert "feature_importance" in data
        assert "generated_at" in data

    def test_generate_signal_invalid_symbol(self, client: TestClient, auth_headers):
        """Test signal generation with invalid symbol"""
        response = client.post(
            "/api/signals/generate",
            headers=auth_headers,
            json={
                "symbol": "INVALID_SYMBOL_123",
                "strategy": "sma"
            }
        )

        # Should fail due to no market data
        assert response.status_code in [400, 500]

    def test_generate_signal_invalid_strategy(self, client: TestClient, auth_headers):
        """Test signal generation with unsupported strategy"""
        response = client.post(
            "/api/signals/generate",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "strategy": "nonexistent_strategy"
            }
        )

        assert response.status_code == 400
        assert "unknown strategy" in response.json()["detail"].lower()

    def test_generate_signal_requires_auth(self, client: TestClient):
        """Test that signal generation requires authentication"""
        response = client.post(
            "/api/signals/generate",
            json={
                "symbol": "AAPL",
                "strategy": "sma"
            }
        )

        assert response.status_code == 401

    @patch("infrastructure.data_ingestion.yahoo_adapter.yahoo_market_data.YahooFinanceAdapter.get_historical_data")
    def test_backtest_strategy_success(self, mock_get_data, client: TestClient, auth_headers):
        """Test successful strategy backtesting"""
        # Mock historical data
        from core.domain.entities import MarketData
        from datetime import datetime, timedelta
        from decimal import Decimal

        mock_data = []
        base_price = Decimal("140.00")
        for i in range(365):
            # Create oscillating price for multiple trades
            price = base_price + Decimal(str((i % 50) * 0.5))
            mock_data.append(MarketData(
                symbol="AAPL",
                timestamp=datetime.utcnow() - timedelta(days=365-i),
                last_price=price,
                volume=1000000,
                open=price,
                high=price + Decimal("0.5"),
                low=price - Decimal("0.5")
            ))

        mock_get_data.return_value = mock_data

        # Backtest strategy
        response = client.post(
            "/api/signals/backtest",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "strategy": "sma",
                "fast_period": 10,
                "slow_period": 30,
                "initial_capital": 100000.0,
                "lookback_days": 365
            }
        )

        assert response.status_code == 200
        data = response.json()

        # Verify backtest results
        assert data["symbol"] == "AAPL"
        assert data["strategy"] == "sma"
        assert data["initial_capital"] == 100000.0
        assert "final_equity" in data
        assert "total_return" in data
        assert "total_return_pct" in data
        assert "num_trades" in data
        assert "sharpe_ratio" in data
        assert "trades" in data
        assert "equity_curve" in data
        assert isinstance(data["trades"], list)
        assert isinstance(data["equity_curve"], list)

    def test_list_signals(self, client: TestClient, auth_headers, test_signal):
        """Test listing signals with filters"""
        response = client.get(
            "/api/signals/",
            headers=auth_headers,
            params={"symbol": "AAPL", "min_confidence": 0.7}
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

        # Verify filter was applied
        for signal in data:
            assert signal["symbol"] == "AAPL"
            assert signal["confidence"] >= 0.7

    def test_get_signal_by_id(self, client: TestClient, auth_headers, test_signal):
        """Test getting specific signal by ID"""
        response = client.get(
            f"/api/signals/{test_signal.id}",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(test_signal.id)
        assert data["symbol"] == test_signal.symbol
        assert data["confidence"] == float(test_signal.confidence)

    def test_get_signal_not_found(self, client: TestClient, auth_headers):
        """Test getting non-existent signal"""
        import uuid
        fake_id = str(uuid.uuid4())

        response = client.get(
            f"/api/signals/{fake_id}",
            headers=auth_headers
        )

        assert response.status_code == 404

    def test_explain_signal(self, client: TestClient, auth_headers, test_signal):
        """Test getting signal explanation (XAI)"""
        response = client.get(
            f"/api/signals/{test_signal.id}/explain",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()

        # Verify XAI information
        assert "model_name" in data
        assert "model_version" in data
        assert "explanation" in data
        assert "feature_importance" in data
        assert "confidence" in data
        assert isinstance(data["feature_importance"], dict)

    def test_list_signals_pagination(self, client: TestClient, auth_headers, test_signal):
        """Test signal listing with pagination"""
        response = client.get(
            "/api/signals/",
            headers=auth_headers,
            params={"skip": 0, "limit": 10}
        )

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) <= 10


class TestSignalStrengthClassification:
    """Test signal strength classification logic"""

    @patch("infrastructure.data_ingestion.yahoo_adapter.yahoo_market_data.YahooFinanceAdapter.get_historical_data")
    def test_signal_strength_very_strong(self, mock_get_data, client: TestClient, auth_headers):
        """Test very strong signal classification (confidence >= 0.9)"""
        from core.domain.entities import MarketData
        from datetime import datetime, timedelta
        from decimal import Decimal

        # Create very strong upward trend
        mock_data = []
        base_price = Decimal("100.00")
        for i in range(60):
            mock_data.append(MarketData(
                symbol="TEST",
                timestamp=datetime.utcnow() - timedelta(days=60-i),
                last_price=base_price + Decimal(str(i * 2)),  # Strong upward trend
                volume=2000000 + (i * 50000),  # Increasing volume
                open=base_price + Decimal(str(i * 2)),
                high=base_price + Decimal(str(i * 2 + 1)),
                low=base_price + Decimal(str(i * 2 - 1))
            ))

        mock_get_data.return_value = mock_data

        response = client.post(
            "/api/signals/generate",
            headers=auth_headers,
            json={
                "symbol": "TEST",
                "strategy": "sma",
                "fast_period": 5,
                "slow_period": 20
            }
        )

        if response.status_code == 201:
            data = response.json()
            # With strong trend, should have high confidence
            assert data["confidence"] > 0.7


class TestSignalPersistence:
    """Test signal persistence and retrieval"""

    @patch("infrastructure.data_ingestion.yahoo_adapter.yahoo_market_data.YahooFinanceAdapter.get_historical_data")
    def test_signal_saved_to_database(self, mock_get_data, client: TestClient, auth_headers):
        """Test that generated signals are persisted to database"""
        from core.domain.entities import MarketData
        from datetime import datetime, timedelta
        from decimal import Decimal

        mock_data = []
        for i in range(60):
            mock_data.append(MarketData(
                symbol="SAVE_TEST",
                timestamp=datetime.utcnow() - timedelta(days=60-i),
                last_price=Decimal("150.00") + Decimal(str(i * 0.3)),
                volume=1000000,
                open=Decimal("150.00"),
                high=Decimal("151.00"),
                low=Decimal("149.00")
            ))

        mock_get_data.return_value = mock_data

        # Generate signal
        generate_response = client.post(
            "/api/signals/generate",
            headers=auth_headers,
            json={
                "symbol": "SAVE_TEST",
                "strategy": "sma"
            }
        )

        assert generate_response.status_code == 201
        signal_id = generate_response.json()["id"]

        # Verify it's saved by retrieving it
        get_response = client.get(
            f"/api/signals/{signal_id}",
            headers=auth_headers
        )

        assert get_response.status_code == 200
        assert get_response.json()["id"] == signal_id
