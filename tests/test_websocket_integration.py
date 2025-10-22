"""Integration Tests for WebSocket Real-Time Updates"""

import pytest
import json
from fastapi.testclient import TestClient


class TestWebSocketConnection:
    """Test WebSocket connection lifecycle"""

    def test_websocket_connection_with_valid_token(self, client: TestClient, test_user, auth_headers):
        """Test successful WebSocket connection with valid JWT token"""
        # Extract token from headers
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            # Should receive welcome message
            data = websocket.receive_json()
            assert data["type"] == "connection"
            assert data["status"] == "connected"
            assert "user_id" in data

    def test_websocket_connection_invalid_token(self, client: TestClient):
        """Test WebSocket connection rejection with invalid token"""
        with pytest.raises(Exception):
            with client.websocket_connect("/api/ws/realtime?token=invalid_token"):
                pass

    def test_websocket_connection_no_token(self, client: TestClient):
        """Test WebSocket connection rejection without token"""
        with pytest.raises(Exception):
            with client.websocket_connect("/api/ws/realtime"):
                pass

    def test_websocket_ping_pong(self, client: TestClient, auth_headers):
        """Test WebSocket heartbeat/keepalive"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            # Skip welcome message
            websocket.receive_json()

            # Send ping
            websocket.send_json({"action": "ping"})

            # Should receive pong
            response = websocket.receive_json()
            assert response["type"] == "pong"
            assert "timestamp" in response


class TestWebSocketChannelSubscription:
    """Test WebSocket channel subscription system"""

    def test_subscribe_to_signals_channel(self, client: TestClient, auth_headers):
        """Test subscribing to signals channel"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            # Skip welcome message
            websocket.receive_json()

            # Subscribe to signals
            websocket.send_json({
                "action": "subscribe",
                "channel": "signals"
            })

            # Should receive subscription confirmation
            response = websocket.receive_json()
            assert response["type"] == "subscription"
            assert response["status"] == "subscribed"
            assert response["channel"] == "signals"

    def test_subscribe_to_trades_channel(self, client: TestClient, auth_headers):
        """Test subscribing to trades channel"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            websocket.send_json({
                "action": "subscribe",
                "channel": "trades"
            })

            response = websocket.receive_json()
            assert response["type"] == "subscription"
            assert response["channel"] == "trades"

    def test_subscribe_to_portfolio_channel(self, client: TestClient, auth_headers):
        """Test subscribing to portfolio channel"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            websocket.send_json({
                "action": "subscribe",
                "channel": "portfolio"
            })

            response = websocket.receive_json()
            assert response["type"] == "subscription"
            assert response["channel"] == "portfolio"

    def test_subscribe_invalid_channel(self, client: TestClient, auth_headers):
        """Test subscribing to invalid channel sends error"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            websocket.send_json({
                "action": "subscribe",
                "channel": "invalid_channel"
            })

            response = websocket.receive_json()
            assert response["type"] == "error"

    def test_unsubscribe_from_channel(self, client: TestClient, auth_headers):
        """Test unsubscribing from channel"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            # Subscribe first
            websocket.send_json({"action": "subscribe", "channel": "signals"})
            websocket.receive_json()  # Skip subscription confirmation

            # Unsubscribe
            websocket.send_json({"action": "unsubscribe", "channel": "signals"})

            response = websocket.receive_json()
            assert response["type"] == "subscription"
            assert response["status"] == "unsubscribed"
            assert response["channel"] == "signals"

    def test_multiple_channel_subscriptions(self, client: TestClient, auth_headers):
        """Test subscribing to multiple channels simultaneously"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            # Subscribe to signals
            websocket.send_json({"action": "subscribe", "channel": "signals"})
            response1 = websocket.receive_json()
            assert response1["channel"] == "signals"

            # Subscribe to trades
            websocket.send_json({"action": "subscribe", "channel": "trades"})
            response2 = websocket.receive_json()
            assert response2["channel"] == "trades"

            # Subscribe to portfolio
            websocket.send_json({"action": "subscribe", "channel": "portfolio"})
            response3 = websocket.receive_json()
            assert response3["channel"] == "portfolio"


class TestDedicatedWebSocketEndpoints:
    """Test dedicated channel WebSocket endpoints"""

    def test_signals_websocket_auto_subscribe(self, client: TestClient, auth_headers):
        """Test dedicated signals WebSocket auto-subscribes to signals channel"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/signals?token={token}") as websocket:
            # Should receive welcome message
            welcome = websocket.receive_json()
            assert welcome["type"] == "connection"

            # Should receive auto-subscription confirmation
            subscription = websocket.receive_json()
            assert subscription["type"] == "subscription"
            assert subscription["channel"] == "signals"
            assert subscription["status"] == "subscribed"

    def test_trades_websocket_auto_subscribe(self, client: TestClient, auth_headers):
        """Test dedicated trades WebSocket auto-subscribes to trades channel"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/trades?token={token}") as websocket:
            welcome = websocket.receive_json()
            subscription = websocket.receive_json()
            assert subscription["channel"] == "trades"

    def test_portfolio_websocket_auto_subscribe(self, client: TestClient, auth_headers):
        """Test dedicated portfolio WebSocket auto-subscribes to portfolio channel"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/portfolio?token={token}") as websocket:
            welcome = websocket.receive_json()
            subscription = websocket.receive_json()
            assert subscription["channel"] == "portfolio"


class TestWebSocketStatistics:
    """Test WebSocket connection statistics endpoint"""

    def test_websocket_stats_endpoint(self, client: TestClient, auth_headers):
        """Test getting WebSocket connection statistics"""
        response = client.get(
            "/api/ws/stats",
            headers=auth_headers
        )

        assert response.status_code == 200
        data = response.json()
        assert "total_connections" in data
        assert "total_users" in data
        assert "channels" in data
        assert "timestamp" in data


class TestWebSocketMessageFormats:
    """Test WebSocket message format validation"""

    def test_invalid_json_message(self, client: TestClient, auth_headers):
        """Test sending invalid JSON returns error"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            # Send invalid JSON
            websocket.send_text("this is not json")

            response = websocket.receive_json()
            assert response["type"] == "error"
            assert "json" in response["message"].lower()

    def test_unknown_action(self, client: TestClient, auth_headers):
        """Test sending unknown action returns error"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            websocket.send_json({"action": "unknown_action"})

            response = websocket.receive_json()
            assert response["type"] == "error"


class TestWebSocketBroadcasting:
    """Test WebSocket message broadcasting functionality"""

    def test_market_data_subscription_with_symbols(self, client: TestClient, auth_headers):
        """Test market_data channel subscription with symbol filters"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            # Subscribe to market_data with specific symbols
            websocket.send_json({
                "action": "subscribe",
                "channel": "market_data",
                "symbols": ["AAPL", "MSFT", "GOOGL"]
            })

            response = websocket.receive_json()
            assert response["type"] == "subscription"
            assert response["channel"] == "market_data"


class TestWebSocketErrorHandling:
    """Test WebSocket error handling"""

    def test_websocket_handles_connection_close(self, client: TestClient, auth_headers):
        """Test WebSocket handles connection close gracefully"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as websocket:
            websocket.receive_json()  # Skip welcome

            # Subscribe to a channel
            websocket.send_json({"action": "subscribe", "channel": "signals"})
            websocket.receive_json()  # Skip subscription confirmation

        # Connection should be closed cleanly without errors
        # The connection manager should have cleaned up

    def test_websocket_handles_multiple_connections_same_user(self, client: TestClient, auth_headers):
        """Test WebSocket handles multiple connections from same user"""
        token = auth_headers["Authorization"].split(" ")[1]

        with client.websocket_connect(f"/api/ws/realtime?token={token}") as ws1:
            ws1.receive_json()  # Skip welcome

            with client.websocket_connect(f"/api/ws/realtime?token={token}") as ws2:
                ws2.receive_json()  # Skip welcome

                # Both connections should be active
                ws1.send_json({"action": "ping"})
                response1 = ws1.receive_json()
                assert response1["type"] == "pong"

                ws2.send_json({"action": "ping"})
                response2 = ws2.receive_json()
                assert response2["type"] == "pong"
