import time
import asyncio
from typing import Dict, Optional, Any

class TokenStorage:
    def __init__(self, ttl_seconds: int = 24 * 3600):
        self.store: Dict[str, Dict[str, Any]] = {}
        self.ttl = ttl_seconds
        self._cleanup_task: Optional[asyncio.Task] = None

    def set(self, token: str, data: Any):
        self.store[token] = {
            "data": data,
            "created_at": time.time()
        }

    def get(self, token: str) -> Optional[Any]:
        entry = self.store.get(token)
        if not entry:
            return None

        if time.time() - entry["created_at"] > self.ttl:
            del self.store[token]
            return None

        return entry["data"]

    def delete(self, token: str):
        if token in self.store:
            del self.store[token]

    async def start_cleanup_loop(self):
        while True:
            await asyncio.sleep(3600)  # Check every hour
            now = time.time()
            to_remove = [
                token for token, entry in self.store.items()
                if now - entry["created_at"] > self.ttl
            ]
            for token in to_remove:
                del self.store[token]

storage = TokenStorage()
