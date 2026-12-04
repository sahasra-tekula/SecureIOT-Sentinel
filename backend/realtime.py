import asyncio
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.connections: set[WebSocket] = set()

    async def broadcast(self, event):
        async def send(ws):
            try:
                await asyncio.wait_for(ws.send_json(event), timeout=1)
            except Exception:
                self.connections.discard(ws)
        await asyncio.gather(*(send(ws) for ws in tuple(self.connections)))

