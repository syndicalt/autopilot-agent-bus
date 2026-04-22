"""
Autopilot Agent Bus — Local AI inference hub for multi-app agent ecosystems.

A FastAPI service that hosts embedding and LLM models, exposes classification
endpoints, and allows any application to register as a "plugin" with its own
category definitions.

Architecture:
    Apps (spokes)  ←→  Agent Bus (hub)  ←→  Models (local or cloud)

Usage:
    uvicorn bus.main:app --host 127.0.0.1 --port 8765
"""

import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from bus.config import BUS_PORT, CACHE_DIR, PLUGIN_DIR
from bus.models import get_embedder, get_llm
from bus.plugins import load_plugins, get_plugin
from bus.cache import EmbeddingCache
from bus.cloud_jet import jet_classify

app = FastAPI(title="Autopilot Agent Bus", version="0.1.0")
_cache = EmbeddingCache()
_plugins = {}


class ClassifyRequest(BaseModel):
    plugin_id: str
    text: str
    categories: list[str] | None = None
    use_cloud: bool = False
    min_confidence: float = 0.0


class EmbedRequest(BaseModel):
    texts: list[str]


class StatusResponse(BaseModel):
    ready: bool
    models: list[str]
    plugins: list[str]
    cloud_ready: bool


@app.on_event("startup")
def startup():
    global _plugins
    _plugins = load_plugins(PLUGIN_DIR)
    print(f"[BUS] Loaded {len(_plugins)} plugins")
    print(f"[BUS] Cache dir: {CACHE_DIR}")


@app.get("/status", response_model=StatusResponse)
def status():
    return StatusResponse(
        ready=get_embedder() is not None,
        models=list_active_models(),
        plugins=list(_plugins.keys()),
        cloud_ready=os.getenv("OPENAI_API_KEY") is not None,
    )


@app.post("/classify")
def classify(req: ClassifyRequest):
    plugin = get_plugin(_plugins, req.plugin_id)
    if plugin is None:
        raise HTTPException(status_code=404, detail=f"Plugin '{req.plugin_id}' not found")

    cats = req.categories or plugin.get("categories", [])
    if not cats:
        raise HTTPException(status_code=400, detail="No categories provided")

    # Local embedding classification
    embedder = get_embedder()
    if embedder is None:
        if req.use_cloud:
            return _cloud_classify(req.text, cats)
        raise HTTPException(status_code=503, detail="No local model loaded and cloud disabled")

    result = _local_classify(req.text, cats, embedder)

    # Cloud jet: if confidence too low and cloud enabled
    if result["confidence"] < req.min_confidence and req.use_cloud:
        return _cloud_classify(req.text, cats)

    return result


@app.post("/embed")
def embed(req: EmbedRequest):
    embedder = get_embedder()
    if embedder is None:
        raise HTTPException(status_code=503, detail="Embedder not loaded")

    vectors = embedder.encode(req.texts, convert_to_numpy=True)
    return {"vectors": vectors.tolist()}


@app.post("/plugins/register")
def register_plugin(manifest: dict[str, Any]):
    """Register a new plugin dynamically."""
    plugin_id = manifest.get("id")
    if not plugin_id:
        raise HTTPException(status_code=400, detail="Plugin manifest must have 'id'")
    _plugins[plugin_id] = manifest
    return {"registered": plugin_id}


@app.get("/plugins")
def list_plugins():
    return {"plugins": list(_plugins.keys())}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def list_active_models() -> list[str]:
    models = []
    if get_embedder() is not None:
        models.append("embedder")
    if get_llm() is not None:
        models.append("llm")
    return models


def _local_classify(text: str, categories: list[str], embedder) -> dict:
    # Check cache first
    cached = _cache.get(text, categories)
    if cached:
        return cached

    cat_embeddings = embedder.encode(categories, convert_to_numpy=True)
    text_embedding = embedder.encode([text], convert_to_numpy=True)

    similarities = np.dot(cat_embeddings, text_embedding.T).flatten()
    best_idx = int(np.argmax(similarities))
    best_score = float(similarities[best_idx])

    result = {
        "category": categories[best_idx],
        "confidence": best_score,
        "source": "local",
        "all_scores": {cat: float(score) for cat, score in zip(categories, similarities)},
    }
    _cache.set(text, categories, result)
    return result


def _cloud_classify(text: str, categories: list[str]) -> dict:
    result = jet_classify(text, categories)
    result["source"] = "cloud"
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=BUS_PORT)
