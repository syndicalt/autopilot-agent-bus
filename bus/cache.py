"""
Embedding result cache.

Caches classification results keyed by (text, categories_tuple) to avoid
re-computing embeddings for identical inputs across multiple apps.
"""

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from bus.config import CACHE_DIR

DEFAULT_TTL_SECONDS = 3600  # 1 hour


class EmbeddingCache:
    def __init__(self, ttl: int = DEFAULT_TTL_SECONDS):
        self.ttl = ttl
        self._memory: dict[str, tuple[float, dict]] = {}

    def _key(self, text: str, categories: list[str]) -> str:
        payload = json.dumps({"text": text, "categories": categories}, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()

    def get(self, text: str, categories: list[str]) -> dict | None:
        key = self._key(text, categories)
        entry = self._memory.get(key)
        if entry is None:
            # Try disk cache
            disk_path = CACHE_DIR / f"{key}.json"
            if disk_path.exists():
                try:
                    entry = json.loads(disk_path.read_text())
                    self._memory[key] = (entry["ts"], entry["result"])
                except Exception:
                    return None
            else:
                return None

        ts, result = entry
        if time.time() - ts > self.ttl:
            self._memory.pop(key, None)
            return None
        return result

    def set(self, text: str, categories: list[str], result: dict):
        key = self._key(text, categories)
        ts = time.time()
        self._memory[key] = (ts, result)
        # Also write to disk for persistence across restarts
        disk_path = CACHE_DIR / f"{key}.json"
        disk_path.write_text(json.dumps({"ts": ts, "result": result}, indent=2))
