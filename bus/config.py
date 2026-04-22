"""
Bus configuration and paths.
"""

import os
from pathlib import Path

BUS_PORT = int(os.getenv("AUTOPILOT_BUS_PORT", "8765"))
BUS_HOST = os.getenv("AUTOPILOT_BUS_HOST", "127.0.0.1")

# Data directories
DATA_ROOT = Path.home() / ".local/share/autopilot-agent-bus"
CACHE_DIR = DATA_ROOT / "cache"
PLUGIN_DIR = Path(__file__).parent.parent / "plugins"
MODEL_DIR = DATA_ROOT / "models"

for d in (CACHE_DIR, MODEL_DIR):
    d.mkdir(parents=True, exist_ok=True)
