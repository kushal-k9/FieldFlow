"""WebSocket connections per conversation, used to push live pipeline progress.

Today it sends status events (transcribing, thinking, tool calls...). The same channel is where
streamed audio chunks will go when the pipeline becomes fully streaming.
"""

import logging
from collections import defaultdict
from typing import Any

import anyio.from_thread
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: dict[int, set[WebSocket]] = defaultdict(set)

    async def connect(self, conversation_id: int, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections[conversation_id].add(websocket)

    def disconnect(self, conversation_id: int, websocket: WebSocket) -> None:
        self._connections[conversation_id].discard(websocket)
        if not self._connections[conversation_id]:
            del self._connections[conversation_id]

    async def broadcast(self, conversation_id: int, event: dict[str, Any]) -> None:
        for websocket in list(self._connections.get(conversation_id, ())):
            try:
                await websocket.send_json(event)
            except Exception:
                self.disconnect(conversation_id, websocket)

    def emitter(self, conversation_id: int):
        """A plain function that sync code (running in FastAPI's thread pool) can call to send an event."""

        def emit(event_type: str, data: dict[str, Any] | None = None) -> None:
            if conversation_id not in self._connections:
                return
            try:
                anyio.from_thread.run(self.broadcast, conversation_id, {"type": event_type, **(data or {})})
            except RuntimeError:
                pass  # not called from a worker thread (e.g. a unit test): nothing to send to

        return emit


manager = ConnectionManager()
