"""
Python client for the Autopilot Agent Bus.

Install:
    pip install autopilot-bus

Usage:
    from autopilot_bus import BusClient

    client = BusClient()
    result = client.classify(
        plugin_id="autopilot",
        text="invoice_2024.pdf",
        categories=["Receipts", "Documents", "Images"],
    )
    print(result["category"])  # "Receipts"
"""

import json
import urllib.request
import urllib.error
from typing import Any

DEFAULT_URL = "http://127.0.0.1:8765"


class BusClient:
    def __init__(self, base_url: str = DEFAULT_URL):
        self.base_url = base_url.rstrip("/")

    def status(self) -> dict[str, Any]:
        return self._get("/status")

    def classify(
        self,
        plugin_id: str,
        text: str,
        categories: list[str] | None = None,
        use_cloud: bool = False,
        min_confidence: float = 0.0,
    ) -> dict[str, Any]:
        payload = {
            "plugin_id": plugin_id,
            "text": text,
            "categories": categories,
            "use_cloud": use_cloud,
            "min_confidence": min_confidence,
        }
        return self._post("/classify", payload)

    def embed(self, texts: list[str]) -> dict[str, Any]:
        return self._post("/embed", {"texts": texts})

    def register_plugin(self, manifest: dict[str, Any]) -> dict[str, Any]:
        return self._post("/plugins/register", manifest)

    def _get(self, path: str) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            with urllib.request.urlopen(url, timeout=5.0) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            raise BusError(f"HTTP {e.code}: {e.reason}")
        except Exception as e:
            raise BusError(f"Connection failed: {e}")

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            url, data=data, headers={"Content-Type": "application/json"}, method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            raise BusError(f"HTTP {e.code}: {body}")
        except Exception as e:
            raise BusError(f"Connection failed: {e}")


class BusError(Exception):
    pass
