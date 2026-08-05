"""Frontend WebSocket connection manager.

Manages active frontend WebSocket connections and handles broadcasting
of market data to connected clients.
"""

import logging
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ClientWebsocketManager:
    """
    Manages active frontend WebSocket connections and handles broadcasting.
    """
    def __init__(self):
        self.clients: list[WebSocket] = []

    def get_count(self) -> int:
        return len(self.clients)

    async def broadcast(self, data: dict):
        for client in self.clients[:]:
            try:
                await client.send_json(data)
            except Exception:
                if client in self.clients:
                    self.clients.remove(client)


# Global singleton for frontend connections
client_ws_manager = ClientWebsocketManager()
