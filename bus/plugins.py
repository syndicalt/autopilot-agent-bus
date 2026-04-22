"""
Plugin registry.

Plugins are JSON manifests that define an agent's classification needs.
They can be loaded from disk or registered dynamically at runtime.
"""

import json
from pathlib import Path
from typing import Any


def load_plugins(plugin_dir: Path) -> dict[str, dict]:
    """Load all plugin manifests from the plugins directory."""
    plugins = {}
    if not plugin_dir.exists():
        return plugins

    for manifest_path in plugin_dir.rglob("*.json"):
        try:
            data = json.loads(manifest_path.read_text())
            plugin_id = data.get("id")
            if plugin_id:
                plugins[plugin_id] = data
        except Exception as e:
            print(f"[BUS] Failed to load plugin {manifest_path}: {e}")
    return plugins


def get_plugin(plugins: dict[str, dict], plugin_id: str) -> dict | None:
    return plugins.get(plugin_id)
