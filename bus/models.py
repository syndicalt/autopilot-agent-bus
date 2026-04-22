"""
Model registry and lazy loading.

Supports multiple embedders and optional LLM backends.
New models can be registered here without changing bus logic.
"""

import threading
from typing import Any

from bus.config import MODEL_DIR

_embedder = None
_llm = None
_lock = threading.Lock()


def get_embedder() -> Any | None:
    """Lazy-load the sentence-transformers embedder."""
    global _embedder
    if _embedder is not None:
        return _embedder

    with _lock:
        if _embedder is not None:
            return _embedder
        try:
            from sentence_transformers import SentenceTransformer
            _embedder = SentenceTransformer(
                "all-MiniLM-L6-v2",
                cache_folder=str(MODEL_DIR),
            )
            print("[BUS] Embedder loaded: all-MiniLM-L6-v2")
        except Exception as e:
            print(f"[BUS] Failed to load embedder: {e}")
    return _embedder


def get_llm() -> Any | None:
    """Lazy-load optional LLM backend (e.g. llama.cpp, transformers)."""
    global _llm
    # Placeholder for future LLM support
    return _llm
