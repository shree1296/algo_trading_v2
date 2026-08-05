"""Bot Run Log WebSocket endpoint — /api/v2/ws/bot-log

Dashboard V2 connects here to receive real-time pipeline events.
"""

from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from backend_v2.api.bot_log_service import bot_log_service

router = APIRouter()


@router.websocket("/api/v2/ws/bot-log")
async def bot_log_websocket(websocket: WebSocket) -> None:
    """WebSocket endpoint for Bot Run Log.

    On connect:
        1. Client receives a 'replay' message with the last 500 events.
        2. Then receives live events as they happen (type: 'event').

    The stream is one-way (server → client). Client pings are acknowledged
    with {"type": "pong"}.
    """
    await bot_log_service.handle_connection(websocket)

