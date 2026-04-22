# Autopilot Agent Bus

A **local AI inference hub** for multi-app agent ecosystems. Hosts embedding models and LLMs behind a simple HTTP API, so any application can become intelligent without bundling PyTorch.

> The "brain" extracted from Autopilot, generalized for any agent.

---

## Why?

| Problem | Solution |
|---------|----------|
| Every app bundles its own 2GB PyTorch | One shared bus, any number of apps |
| Model loads into RAM per app | Model loads once, shared across all consumers |
| Updating the model means rebuilding every app | Update the bus, all apps benefit instantly |
| Heuristics get duplicated | Each app defines its own categories via plugins |
| Local model is sometimes wrong | Optional "cloud jet" to OpenAI/Anthropic |

---

## Quick Start

```bash
git clone https://github.com/syndicalt/autopilot-agent-bus.git
cd autopilot-agent-bus
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Start the bus
python -m bus.main
```

The bus runs on `http://127.0.0.1:8765`.

---

## Architecture

```
App A (Autopilot)          App B (Screenshot Tagger)
    |                            |
    +---------> Bus <------------+
                |
    +-----------+-----------+
    |                       |
Local Models            Cloud Jet
(all-MiniLM-L6-v2)      (OpenAI/Claude)
```

**Hub-and-spoke pattern:**
- **Hub (Bus):** Runs the models, caches embeddings, handles plugin registry
- **Spokes (Apps):** HTTP clients that send text and receive classifications
- **Jet (Cloud):** Optional fallback when local confidence is too low

---

## HTTP API

### `GET /status`
Returns bus readiness and loaded models.

```json
{
  "ready": true,
  "models": ["embedder"],
  "plugins": ["autopilot"]
}
```

### `POST /classify`
Classify text into one of the provided categories.

```json
{
  "plugin_id": "autopilot",
  "text": "invoice_2024.pdf",
  "categories": ["Receipts", "Documents", "Images"],
  "use_cloud": false,
  "min_confidence": 0.0
}
```

Response:
```json
{
  "category": "Receipts",
  "confidence": 0.87,
  "source": "local",
  "all_scores": { "Receipts": 0.87, "Documents": 0.45, "Images": 0.12 }
}
```

### `POST /embed`
Get raw embedding vectors for a list of texts.

```json
{
  "texts": ["hello world", "goodbye moon"]
}
```

### `POST /plugins/register`
Register a new plugin dynamically.

```json
{
  "id": "my-app",
  "name": "My Cool App",
  "categories": ["A", "B", "C"]
}
```

---

## Plugins

Plugins are JSON manifests that define an app's classification needs. Place them in `plugins/` or register at runtime.

Example: `plugins/autopilot.json`
```json
{
  "id": "autopilot",
  "name": "Autopilot File Organizer",
  "categories": ["Images", "Documents", "Receipts", "Audio", "Video", "Archives", "Code", "Installers", "Miscellaneous"],
  "category_descriptions": {
    "Images": "photos pictures screenshots jpg png gif",
    "Documents": "documents text pdf word doc txt",
    ...
  }
}
```

---

## Python Client

```bash
cd clients/python
pip install -e .
```

```python
from autopilot_bus import BusClient

client = BusClient("http://127.0.0.1:8765")

result = client.classify(
    plugin_id="autopilot",
    text="invoice_2024.pdf",
    categories=["Receipts", "Documents", "Images"],
)

print(result["category"])  # "Receipts"
```

---

## Cloud Jet

When local confidence is too low, the bus can "jet" to a cloud LLM.

Set your API key:
```bash
export OPENAI_API_KEY="sk-..."
```

Then set `use_cloud: true` and `min_confidence: 0.6` in your `/classify` request.

If no API key is configured, the bus falls back gracefully to the best local guess.

---

## Roadmap

- [ ] Multi-model support (embeddings + LLM + vision)
- [ ] Plugin marketplace / registry
- [ ] Streaming embeddings for large batches
- [ ] GPU acceleration toggle
- [ ] Windows / macOS service wrappers
- [ ] Docker image for headless deployment

---

## License

MIT
