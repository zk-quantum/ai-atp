"""Integration Tests for Trading Operations"""

import pytest
from fastapi.testclient import TestClient
from decimal import Decimal


class TestTradingWorkflow:
    """Test complete trading workflows"""

    def test_create_trade_success(self, client: TestClient, auth_headers, test_signal):
        """Test successful trade creation"""
        response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "direction": "buy",
                "quantity": 100,
                "entry_price": 150.50,
                "stop_loss": 147.00,
                "take_profit": 155.00,
                "signal_id": str(test_signal.id),
                "strategy_name": "SMA_Crossover",
                "confidence_score": 0.85
            }
        )

        assert response.status_code == 201
        data = response.json()

        # Verify trade structure
        assert "id" in data
        assert data["symbol"] == "AAPL"
        assert data["direction"] == "buy"
        assert data["quantity"] == "100"
        assert data["entry_price"] == "150.50"
        assert data["stop_loss"] == "147.00"
        assert data["take_profit"] == "155.00"
        assert data["status"] == "pending"
        assert data["signal_id"] == str(test_signal.id)
        assert data["strategy_name"] == "SMA_Crossover"
        assert data["confidence_score"] == 0.85

    def test_create_trade_exceeds_max_position(self, client: TestClient, auth_headers):
        """Test trade creation that exceeds max position size"""
        response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "direction": "buy",
                "quantity": 10000,  # Huge quantity
                "entry_price": 150.00,
                "stop_loss": 145.00,
                "take_profit": 160.00
            }
        )

        assert response.status_code == 400
        assert "exceeds maximum position size" in response.json()["detail"].lower()

    def test_create_trade_requires_auth(self, client: TestClient):
        """Test that trade creation requires authentication"""
        response = client.post(
            "/api/trading/",
            json={
                "symbol": "AAPL",
                "direction": "buy",
                "quantity": 100,
                "entry_price": 150.00
            }
        )

        assert response.status_code == 401

    def test_list_user_trades(self, client: TestClient, auth_headers):
        """Test listing trades for current user"""
        # Create a trade first
        create_response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "MSFT",
                "direction": "buy",
                "quantity": 50,
                "entry_price": 380.00
            }
        )

        assert create_response.status_code == 201

        # List trades
        list_response = client.get(
            "/api/trading/",
            headers=auth_headers
        )

        assert list_response.status_code == 200
        data = list_response.json()
        assert isinstance(data, list)
        assert len(data) >= 1

        # Verify created trade is in list
        symbols = [trade["symbol"] for trade in data]
        assert "MSFT" in symbols

    def test_list_trades_filter_by_symbol(self, client: TestClient, auth_headers):
        """Test filtering trades by symbol"""
        # Create trades for different symbols
        client.post(
            "/api/trading/",
            headers=auth_headers,
            json={"symbol": "AAPL", "direction": "buy", "quantity": 10, "entry_price": 150.00}
        )

        client.post(
            "/api/trading/",
            headers=auth_headers,
            json={"symbol": "MSFT", "direction": "buy", "quantity": 10, "entry_price": 380.00}
        )

        # Filter by AAPL
        response = client.get(
            "/api/trading/",
            headers=auth_headers,
            params={"symbol": "AAPL"}
        )

        assert response.status_code == 200
        data = response.json()
        for trade in data:
            assert trade["symbol"] == "AAPL"

    def test_get_trade_by_id(self, client: TestClient, auth_headers):
        """Test retrieving specific trade by ID"""
        # Create trade
        create_response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "GOOGL",
                "direction": "sell",
                "quantity": 25,
                "entry_price": 140.00
            }
        )

        trade_id = create_response.json()["id"]

        # Get trade by ID
        get_response = client.get(
            f"/api/trading/{trade_id}",
            headers=auth_headers
        )

        assert get_response.status_code == 200
        data = get_response.json()
        assert data["id"] == trade_id
        assert data["symbol"] == "GOOGL"
        assert data["direction"] == "sell"

    def test_get_trade_not_found(self, client: TestClient, auth_headers):
        """Test getting non-existent trade"""
        import uuid
        fake_id = str(uuid.uuid4())

        response = client.get(
            f"/api/trading/{fake_id}",
            headers=auth_headers
        )

        assert response.status_code == 404

    def test_update_trade_status(self, client: TestClient, auth_headers):
        """Test updating trade status"""
        # Create trade
        create_response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "TSLA",
                "direction": "buy",
                "quantity": 50,
                "entry_price": 250.00
            }
        )

        trade_id = create_response.json()["id"]

        # Update status to submitted
        update_response = client.patch(
            f"/api/trading/{trade_id}/status",
            headers=auth_headers,
            json={
                "status": "submitted",
                "order_id": "ORDER123"
            }
        )

        assert update_response.status_code == 200
        data = update_response.json()
        assert data["status"] == "submitted"
        assert data["order_id"] == "ORDER123"
        assert "submitted_at" in data

    def test_update_trade_status_to_filled(self, client: TestClient, auth_headers):
        """Test updating trade status to filled"""
        # Create trade
        create_response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "NVDA",
                "direction": "buy",
                "quantity": 75,
                "entry_price": 500.00
            }
        )

        trade_id = create_response.json()["id"]

        # Update to filled
        update_response = client.patch(
            f"/api/trading/{trade_id}/status",
            headers=auth_headers,
            json={
                "status": "filled",
                "filled_quantity": 75,
                "average_fill_price": 500.50,
                "order_id": "ORDER456",
                "execution_venue": "Alpaca Paper"
            }
        )

        assert update_response.status_code == 200
        data = update_response.json()
        assert data["status"] == "filled"
        assert data["filled_quantity"] == "75"
        assert data["average_fill_price"] == "500.50"
        assert "filled_at" in data

    def test_delete_pending_trade(self, client: TestClient, auth_headers):
        """Test deleting a pending trade"""
        # Create trade
        create_response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "AMD",
                "direction": "buy",
                "quantity": 100,
                "entry_price": 120.00
            }
        )

        trade_id = create_response.json()["id"]

        # Delete trade
        delete_response = client.delete(
            f"/api/trading/{trade_id}",
            headers=auth_headers
        )

        assert delete_response.status_code == 204

        # Verify trade is deleted
        get_response = client.get(
            f"/api/trading/{trade_id}",
            headers=auth_headers
        )

        assert get_response.status_code == 404


class TestTradeRiskManagement:
    """Test risk management in trading"""

    def test_risk_score_calculation(self, client: TestClient, auth_headers):
        """Test that risk score is calculated"""
        response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "direction": "buy",
                "quantity": 100,
                "entry_price": 150.00,
                "confidence_score": 0.8
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "risk_score" in data
        # Risk score should be inverse of confidence
        assert data["risk_score"] == pytest.approx(0.2, abs=0.01)

    def test_max_loss_calculation_buy(self, client: TestClient, auth_headers):
        """Test max loss calculation for buy trade"""
        response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "direction": "buy",
                "quantity": 100,
                "entry_price": 150.00,
                "stop_loss": 145.00
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "max_loss" in data
        # Max loss = (150 - 145) * 100 = 500
        assert float(data["max_loss"]) == pytest.approx(500.0, abs=0.01)

    def test_max_loss_calculation_sell(self, client: TestClient, auth_headers):
        """Test max loss calculation for sell trade"""
        response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": "AAPL",
                "direction": "sell",
                "quantity": 100,
                "entry_price": 150.00,
                "stop_loss": 155.00
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "max_loss" in data
        # Max loss = (155 - 150) * 100 = 500
        assert float(data["max_loss"]) == pytest.approx(500.0, abs=0.01)


class TestSignalTradingIntegration:
    """Test integration between signals and trades"""

    @pytest.mark.asyncio
    async def test_create_trade_from_signal(self, client: TestClient, auth_headers, test_signal):
        """Test creating a trade based on a signal"""
        response = client.post(
            "/api/trading/",
            headers=auth_headers,
            json={
                "symbol": test_signal.symbol,
                "direction": test_signal.direction,
                "quantity": 100,
                "entry_price": float(test_signal.target_entry),
                "stop_loss": float(test_signal.stop_loss),
                "take_profit": float(test_signal.target_exit),
                "signal_id": str(test_signal.id),
                "strategy_name": test_signal.model_name,
                "confidence_score": float(test_signal.confidence)
            }
        )

        assert response.status_code == 201
        data = response.json()

        # Verify trade is linked to signal
        assert data["signal_id"] == str(test_signal.id)
        assert data["symbol"] == test_signal.symbol
        assert data["direction"] == test_signal.direction
        assert data["strategy_name"] == test_signal.model_name
        assert data["confidence_score"] == float(test_signal.confidence)
