"""
Minimal WebUI for your LlamaIndex repo QA with:
- FastAPI HTTP server
- WebSocket for multi-client, low-latency bidirectional messaging
- Single-worker asyncio queue to process LLM queries one-by-one (global serialization)
- Self-hosted static HTML UI served from "/" (single file for simplicity)

Run:
    pip install fastapi uvicorn "llama-index~=0.10" llama-index-llms-ollama llama-index-embeddings-huggingface
    # and the embedding model deps
    pip install "transformers>=4.41" "torch>=2.2" (or use CPU-only per your setup)

    # Start Ollama locally and pull model if needed: `ollama pull llama3`

    uvicorn server:app --host 0.0.0.0 --port 8000 --reload

Open: http://localhost:8000/

Notes:
- All requests are queued and processed by exactly one worker to avoid GPU/CPU contention and ensure reproducible access to the index.
- If you want parallelism later, spin up N workers, but keep N small and be aware of model/index concurrency.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Dict, Optional, Tuple

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse, PlainTextResponse

# --- LlamaIndex setup (load once at startup) ---
from llama_index.core import StorageContext, load_index_from_storage, Settings
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.huggingface import HuggingFaceEmbedding

# Configuration via env vars with sensible defaults
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
EMBED_MODEL = os.getenv("EMBED_MODEL", "BAAI/bge-small-en-v1.5")
INDEX_DIR = os.getenv("INDEX_DIR", "./repo_index")

# Wire local models
Settings.llm = Ollama(model=OLLAMA_MODEL)
Settings.embed_model = HuggingFaceEmbedding(model_name=EMBED_MODEL)

# Load index once
storage = StorageContext.from_defaults(persist_dir=INDEX_DIR)
index = load_index_from_storage(storage)
qe = index.as_query_engine(streaming=False)

# --- App & Queue ---
app = FastAPI(title="Repo QA WebUI", version="1.0")

# One global queue, single worker => strict FIFO, one-at-a-time processing
Job = Tuple[str, asyncio.Future]
job_queue: "asyncio.Queue[Job]" = asyncio.Queue()
worker_task: Optional[asyncio.Task] = None


async def worker() -> None:
    """Single worker that processes queries sequentially."""
    while True:
        question, fut = await job_queue.get()
        try:
            # Run blocking query off the event loop
            answer = await asyncio.to_thread(lambda: str(qe.query(question)))
            if not fut.done():
                fut.set_result({"ok": True, "answer": answer})
        except Exception as e:  # noqa: BLE001
            if not fut.done():
                fut.set_result({"ok": False, "error": f"{type(e).__name__}: {e}"})
        finally:
            job_queue.task_done()


@app.on_event("startup")
async def on_startup() -> None:
    global worker_task
    worker_task = asyncio.create_task(worker())


@app.on_event("shutdown")
async def on_shutdown() -> None:
    # Cancel worker gracefully
    if worker_task:
        worker_task.cancel()
        try:
            await worker_task
        except asyncio.CancelledError:
            pass


# --- Minimal HTML UI (single file) ---
INDEX_HTML = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Repo QA</title>
  <style>
    body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, 'Helvetica Neue', Arial, sans-serif; margin: 0; background:#0b0c10; color:#e5e7eb; }
    header { position: sticky; top: 0; background: #111827; padding: 10px 16px; border-bottom: 1px solid #1f2937; display:flex; gap:12px; align-items:center; }
    input[type=text] { flex:1; background:#0f172a; color:#e5e7eb; border:1px solid #374151; border-radius:10px; padding:10px 12px; font-size:14px; }
    button { background:#2563eb; color:white; border:none; padding:10px 14px; border-radius:10px; font-weight:600; cursor:pointer; }
    button:disabled { opacity:.6; cursor:not-allowed; }
    main { max-width: 900px; margin: 0 auto; padding: 16px; }
    .row { display:flex; gap:10px; margin: 12px 0; align-items:flex-start; }
    .bubble { padding: 12px 14px; border-radius: 12px; max-width: 80%; }
    .me { background:#1d4ed8; color:white; margin-left:auto; }
    .bot { background:#111827; border: 1px solid #1f2937; }
    .meta { font-size:12px; color:#9ca3af; margin-top:4px; }
    .queue { font-size:12px; color:#9ca3af; margin-left: auto; }
  </style>
</head>
<body>
  <header>
    <input id="q" type="text" placeholder="Ask about your repo…" />
    <button id="send">Ask</button>
    <div class="queue" id="qlen"></div>
  </header>
  <main id="log"></main>
<script>
const log = document.getElementById('log');
const input = document.getElementById('q');
const btn = document.getElementById('send');
const qlen = document.getElementById('qlen');
let ws;

function addBubble(text, cls) {
  const row = document.createElement('div');
  row.className = 'row';
  const b = document.createElement('div');
  b.className = 'bubble ' + cls;
  b.textContent = text;
  row.appendChild(b);
  log.appendChild(row);
  window.scrollTo(0, document.body.scrollHeight);
}

function connect() {
  ws = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws');
  ws.onopen = () => { console.log('ws open'); };
  ws.onmessage = (ev) => {
    try {
      const msg = JSON.parse(ev.data);
      if (msg.type === 'queue') {
        qlen.textContent = msg.length > 0 ? `Queue: ${msg.length}` : '';
      } else if (msg.type === 'answer') {
        btn.disabled = false;
        addBubble(msg.answer, 'bot');
      } else if (msg.type === 'error') {
        btn.disabled = false;
        addBubble('Error: ' + msg.error, 'bot');
      }
    } catch (e) { console.error(e); }
  };
  ws.onclose = () => { console.log('ws closed, retrying…'); setTimeout(connect, 1000); };
}

connect();

function ask() {
  const q = input.value.trim();
  if (!q || !ws || ws.readyState !== WebSocket.OPEN) return;
  addBubble(q, 'me');
  btn.disabled = true;
  ws.send(JSON.stringify({ type: 'ask', question: q }));
  input.value = '';
}

btn.onclick = ask;
input.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') ask();
});
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index(_: Request) -> HTMLResponse:
    return HTMLResponse(INDEX_HTML)


@app.get("/healthz")
async def healthz() -> PlainTextResponse:
    return PlainTextResponse("ok")


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    try:
        while True:
            # Periodically push queue length to clients (lightweight backpressure signal)
            await ws.send_text(json.dumps({"type": "queue", "length": job_queue.qsize()}))
            data = await ws.receive_text()
            try:
                msg = json.loads(data)
            except json.JSONDecodeError:
                await ws.send_text(json.dumps({"type": "error", "error": "Invalid JSON"}))
                continue

            if msg.get("type") != "ask" or not isinstance(msg.get("question"), str):
                await ws.send_text(json.dumps({"type": "error", "error": "Expected {type:'ask', question:'...'}"}))
                continue

            question = msg["question"].strip()
            if not question:
                await ws.send_text(json.dumps({"type": "error", "error": "Empty question"}))
                continue

            # Enqueue job and await result
            fut: "asyncio.Future[Dict[str, Any]]" = asyncio.get_event_loop().create_future()
            await job_queue.put((question, fut))

            # Update queue length for all clients by echoing to this client; for global broadcast, use a registry
            await ws.send_text(json.dumps({"type": "queue", "length": job_queue.qsize()}))

            result = await fut
            if result.get("ok"):
                await ws.send_text(json.dumps({"type": "answer", "answer": result["answer"]}))
            else:
                await ws.send_text(json.dumps({"type": "error", "error": result.get("error", "Unknown error")}))
    except WebSocketDisconnect:
        return
    except Exception as e:  # noqa: BLE001
        try:
            await ws.send_text(json.dumps({"type": "error", "error": f"{type(e).__name__}: {e}"}))
        except Exception:
            pass
        return


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)
