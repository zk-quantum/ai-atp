"""WebSocket Connection Manager

Manages WebSocket connections for real-time updates to clients.
Supports multiple channels for different data streams.
"""

from typing import Dict, Set, List, Any
from fastapi import WebSocket
import json
import asyncio
from datetime import datetime
from collections import defaultdict


class ConnectionManager:
    """
    Manages WebSocket connections and broadcasts.

    Features:
    - Multiple channels (signals, trades, portfolio, market_data)
    - User-specific subscriptions
    - Broadcast to all or specific users
    - Connection lifecycle management
    - Automatic cleanup on disconnect
    """

    def __init__(self):
        # Active connections: {user_id: Set[WebSocket]}
        self.active_connections: Dict[str, Set[WebSocket]] = defaultdict(set)

        # Channel subscriptions: {channel: {user_id: Set[WebSocket]}}
        self.channel_subscriptions: Dict[str, Dict[str, Set[WebSocket]]] = defaultdict(
            lambda: defaultdict(set)
        )

        # Connection metadata: {WebSocket: {"user_id": str, "connected_at": datetime}}
        self.connection_metadata: Dict[WebSocket, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        """
        Accept new WebSocket connection.

        Args:
            websocket: WebSocket connection
            user_id: User ID for authentication
        """
        await websocket.accept()

        # Add to active connections
        self.active_connections[user_id].add(websocket)

        # Store metadata
        self.connection_metadata[websocket] = {
            "user_id": user_id,
            "connected_at": datetime.utcnow(),
            "channels": set()
        }

        # Send welcome message
        await self.send_personal_message(
            {
                "type": "connection",
                "status": "connected",
                "user_id": user_id,
                "timestamp": datetime.utcnow().isoformat(),
                "message": "Connected to AI-ATP real-time updates"
            },
            websocket
        )

    def disconnect(self, websocket: WebSocket):
        """
        Remove WebSocket connection.

        Args:
            websocket: WebSocket to disconnect
        """
        if websocket not in self.connection_metadata:
            return

        metadata = self.connection_metadata[websocket]
        user_id = metadata["user_id"]
        channels = metadata.get("channels", set())

        # Remove from active connections
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]

        # Remove from all channel subscriptions
        for channel in channels:
            if channel in self.channel_subscriptions:
                if user_id in self.channel_subscriptions[channel]:
                    self.channel_subscriptions[channel][user_id].discard(websocket)
                    if not self.channel_subscriptions[channel][user_id]:
                        del self.channel_subscriptions[channel][user_id]

        # Remove metadata
        del self.connection_metadata[websocket]

    async def subscribe(self, websocket: WebSocket, channel: str):
        """
        Subscribe connection to a channel.

        Args:
            websocket: WebSocket connection
            channel: Channel name (signals, trades, portfolio, market_data)
        """
        if websocket not in self.connection_metadata:
            return

        metadata = self.connection_metadata[websocket]
        user_id = metadata["user_id"]

        # Add to channel subscriptions
        self.channel_subscriptions[channel][user_id].add(websocket)

        # Update metadata
        metadata["channels"].add(channel)

        # Confirm subscription
        await self.send_personal_message(
            {
                "type": "subscription",
                "status": "subscribed",
                "channel": channel,
                "timestamp": datetime.utcnow().isoformat()
            },
            websocket
        )

    async def unsubscribe(self, websocket: WebSocket, channel: str):
        """
        Unsubscribe connection from a channel.

        Args:
            websocket: WebSocket connection
            channel: Channel name
        """
        if websocket not in self.connection_metadata:
            return

        metadata = self.connection_metadata[websocket]
        user_id = metadata["user_id"]

        # Remove from channel subscriptions
        if channel in self.channel_subscriptions:
            if user_id in self.channel_subscriptions[channel]:
                self.channel_subscriptions[channel][user_id].discard(websocket)

        # Update metadata
        metadata["channels"].discard(channel)

        # Confirm unsubscription
        await self.send_personal_message(
            {
                "type": "subscription",
                "status": "unsubscribed",
                "channel": channel,
                "timestamp": datetime.utcnow().isoformat()
            },
            websocket
        )

    async def send_personal_message(self, message: Dict[str, Any], websocket: WebSocket):
        """
        Send message to specific WebSocket.

        Args:
            message: Message dictionary to send
            websocket: Target WebSocket
        """
        try:
            await websocket.send_json(message)
        except Exception as e:
            # Connection may have closed
            print(f"Error sending personal message: {e}")
            self.disconnect(websocket)

    async def broadcast_to_user(self, message: Dict[str, Any], user_id: str):
        """
        Broadcast message to all connections of a specific user.

        Args:
            message: Message to send
            user_id: Target user ID
        """
        if user_id not in self.active_connections:
            return

        # Send to all user's connections
        disconnected = []
        for websocket in self.active_connections[user_id]:
            try:
                await websocket.send_json(message)
            except Exception as e:
                print(f"Error broadcasting to user {user_id}: {e}")
                disconnected.append(websocket)

        # Clean up disconnected sockets
        for websocket in disconnected:
            self.disconnect(websocket)

    async def broadcast_to_channel(self, message: Dict[str, Any], channel: str, user_id: str = None):
        """
        Broadcast message to channel subscribers.

        Args:
            message: Message to send
            channel: Channel name
            user_id: Optional - send to specific user only
        """
        if channel not in self.channel_subscriptions:
            return

        # If user_id specified, send only to that user's channel subscriptions
        if user_id:
            if user_id in self.channel_subscriptions[channel]:
                disconnected = []
                for websocket in self.channel_subscriptions[channel][user_id]:
                    try:
                        await websocket.send_json(message)
                    except Exception as e:
                        print(f"Error broadcasting to channel {channel} for user {user_id}: {e}")
                        disconnected.append(websocket)

                # Clean up disconnected
                for websocket in disconnected:
                    self.disconnect(websocket)
        else:
            # Broadcast to all users in channel
            for target_user_id, websockets in self.channel_subscriptions[channel].items():
                disconnected = []
                for websocket in websockets:
                    try:
                        await websocket.send_json(message)
                    except Exception as e:
                        print(f"Error broadcasting to channel {channel}: {e}")
                        disconnected.append(websocket)

                # Clean up disconnected
                for websocket in disconnected:
                    self.disconnect(websocket)

    async def broadcast_to_all(self, message: Dict[str, Any]):
        """
        Broadcast message to all connected clients.

        Args:
            message: Message to send
        """
        disconnected = []
        for user_id, websockets in self.active_connections.items():
            for websocket in websockets:
                try:
                    await websocket.send_json(message)
                except Exception as e:
                    print(f"Error broadcasting to all: {e}")
                    disconnected.append(websocket)

        # Clean up disconnected
        for websocket in disconnected:
            self.disconnect(websocket)

    def get_active_users(self) -> List[str]:
        """Get list of currently connected user IDs"""
        return list(self.active_connections.keys())

    def get_user_connection_count(self, user_id: str) -> int:
        """Get number of active connections for a user"""
        return len(self.active_connections.get(user_id, set()))

    def get_channel_subscriber_count(self, channel: str) -> int:
        """Get number of subscribers to a channel"""
        if channel not in self.channel_subscriptions:
            return 0
        return sum(len(sockets) for sockets in self.channel_subscriptions[channel].values())

    def get_stats(self) -> Dict[str, Any]:
        """Get connection statistics"""
        return {
            "total_connections": sum(len(sockets) for sockets in self.active_connections.values()),
            "total_users": len(self.active_connections),
            "channels": {
                channel: self.get_channel_subscriber_count(channel)
                for channel in self.channel_subscriptions.keys()
            },
            "timestamp": datetime.utcnow().isoformat()
        }


# Global connection manager instance
manager = ConnectionManager()
