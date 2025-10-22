"""WebSocket Endpoints for Real-Time Updates

Provides real-time data streams for:
- Trading signals (new signals generated)
- Trade execution updates (order fills, cancellations)
- Portfolio updates (position changes, P&L)
- Market data (live price updates)
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from typing import Optional
import json
from datetime import datetime

from presentation.websocket.connection_manager import manager
from infrastructure.security.authentication.jwt_handler import JWTHandler
import os

router = APIRouter()

# JWT handler for WebSocket authentication
jwt_handler = JWTHandler(
    secret_key=os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
)


async def get_current_user_from_token(token: str) -> Optional[str]:
    """
    Authenticate user from JWT token.

    Args:
        token: JWT access token

    Returns:
        User ID if valid, None otherwise
    """
    payload = jwt_handler.verify_token(token, token_type="access")
    if payload:
        return payload.get("sub")  # User ID
    return None


@router.websocket("/ws/realtime")
async def websocket_realtime(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token")
):
    """
    Main WebSocket endpoint for real-time updates.

    Connection URL: ws://localhost:8000/api/ws/realtime?token=YOUR_JWT_TOKEN

    Features:
    - Multi-channel subscription
    - User-specific updates
    - Automatic reconnection support
    - Message batching for performance

    Message Format (Client -> Server):
    {
        "action": "subscribe" | "unsubscribe" | "ping",
        "channel": "signals" | "trades" | "portfolio" | "market_data",
        "symbols": ["AAPL", "MSFT"]  // Optional for market_data
    }

    Message Format (Server -> Client):
    {
        "type": "signal" | "trade" | "portfolio" | "market_data" | "error",
        "data": {...},
        "timestamp": "ISO timestamp"
    }
    """
    # Authenticate user
    user_id = await get_current_user_from_token(token)
    if not user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return

    # Connect user
    await manager.connect(websocket, user_id)

    try:
        while True:
            # Receive message from client
            message = await websocket.receive_text()

            try:
                data = json.loads(message)
                action = data.get("action")

                if action == "subscribe":
                    channel = data.get("channel")
                    if channel in ["signals", "trades", "portfolio", "market_data"]:
                        await manager.subscribe(websocket, channel)

                        # If market_data, store symbol preferences
                        if channel == "market_data":
                            symbols = data.get("symbols", [])
                            # Store in connection metadata
                            if websocket in manager.connection_metadata:
                                manager.connection_metadata[websocket]["market_symbols"] = symbols

                    else:
                        await manager.send_personal_message(
                            {
                                "type": "error",
                                "message": f"Invalid channel: {channel}",
                                "timestamp": datetime.utcnow().isoformat()
                            },
                            websocket
                        )

                elif action == "unsubscribe":
                    channel = data.get("channel")
                    await manager.unsubscribe(websocket, channel)

                elif action == "ping":
                    # Heartbeat/keepalive
                    await manager.send_personal_message(
                        {
                            "type": "pong",
                            "timestamp": datetime.utcnow().isoformat()
                        },
                        websocket
                    )

                else:
                    await manager.send_personal_message(
                        {
                            "type": "error",
                            "message": f"Unknown action: {action}",
                            "timestamp": datetime.utcnow().isoformat()
                        },
                        websocket
                    )

            except json.JSONDecodeError:
                await manager.send_personal_message(
                    {
                        "type": "error",
                        "message": "Invalid JSON format",
                        "timestamp": datetime.utcnow().isoformat()
                    },
                    websocket
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket)


@router.websocket("/ws/signals")
async def websocket_signals(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token")
):
    """
    Dedicated WebSocket for signal updates.

    Automatically subscribes to signals channel.
    Receives new trading signals as they are generated.

    Message Format:
    {
        "type": "signal",
        "data": {
            "id": "signal-uuid",
            "symbol": "AAPL",
            "direction": "buy",
            "confidence": 0.87,
            "strength": "strong",
            "target_entry": "150.50",
            "explanation": "BULLISH: Fast SMA crossed above...",
            "generated_at": "ISO timestamp"
        },
        "timestamp": "ISO timestamp"
    }
    """
    # Authenticate user
    user_id = await get_current_user_from_token(token)
    if not user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return

    # Connect and auto-subscribe to signals
    await manager.connect(websocket, user_id)
    await manager.subscribe(websocket, "signals")

    try:
        while True:
            # Keep connection alive, listen for ping/pong
            message = await websocket.receive_text()

            try:
                data = json.loads(message)
                if data.get("action") == "ping":
                    await manager.send_personal_message(
                        {"type": "pong", "timestamp": datetime.utcnow().isoformat()},
                        websocket
                    )
            except:
                pass

    except WebSocketDisconnect:
        manager.disconnect(websocket)


@router.websocket("/ws/trades")
async def websocket_trades(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token")
):
    """
    Dedicated WebSocket for trade execution updates.

    Receives real-time updates on trade status changes.

    Message Format:
    {
        "type": "trade_update",
        "data": {
            "trade_id": "trade-uuid",
            "symbol": "AAPL",
            "status": "filled",
            "filled_quantity": 100,
            "average_fill_price": "150.52",
            "updated_at": "ISO timestamp"
        },
        "timestamp": "ISO timestamp"
    }
    """
    # Authenticate user
    user_id = await get_current_user_from_token(token)
    if not user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return

    # Connect and auto-subscribe to trades
    await manager.connect(websocket, user_id)
    await manager.subscribe(websocket, "trades")

    try:
        while True:
            message = await websocket.receive_text()

            try:
                data = json.loads(message)
                if data.get("action") == "ping":
                    await manager.send_personal_message(
                        {"type": "pong", "timestamp": datetime.utcnow().isoformat()},
                        websocket
                    )
            except:
                pass

    except WebSocketDisconnect:
        manager.disconnect(websocket)


@router.websocket("/ws/portfolio")
async def websocket_portfolio(
    websocket: WebSocket,
    token: str = Query(..., description="JWT access token")
):
    """
    Dedicated WebSocket for portfolio updates.

    Receives real-time portfolio value and position changes.

    Message Format:
    {
        "type": "portfolio_update",
        "data": {
            "portfolio_id": "portfolio-uuid",
            "total_value": "125000.00",
            "daily_pnl": "1250.00",
            "positions": {
                "AAPL": {
                    "quantity": 100,
                    "current_price": "155.00",
                    "unrealized_pnl": "450.00"
                }
            },
            "updated_at": "ISO timestamp"
        },
        "timestamp": "ISO timestamp"
    }
    """
    # Authenticate user
    user_id = await get_current_user_from_token(token)
    if not user_id:
        await websocket.close(code=1008, reason="Invalid token")
        return

    # Connect and auto-subscribe to portfolio
    await manager.connect(websocket, user_id)
    await manager.subscribe(websocket, "portfolio")

    try:
        while True:
            message = await websocket.receive_text()

            try:
                data = json.loads(message)
                if data.get("action") == "ping":
                    await manager.send_personal_message(
                        {"type": "pong", "timestamp": datetime.utcnow().isoformat()},
                        websocket
                    )
            except:
                pass

    except WebSocketDisconnect:
        manager.disconnect(websocket)


@router.get("/ws/stats")
async def get_websocket_stats():
    """
    Get WebSocket connection statistics.

    Returns:
        Connection statistics including active users and channel subscriptions
    """
    return manager.get_stats()
