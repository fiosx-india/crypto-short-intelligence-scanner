from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from scanner import ShortScanner

BASE = Path(__file__).parent
scanner = ShortScanner()
scan_lock = asyncio.Lock()
state = {"status": "starting", "last_scan": None, "last_error": None, "markets_scanned": 0, "top5": []}

async def run_scan():
    if scan_lock.locked():
        return state
    async with scan_lock:
        state["status"] = "scanning"
        try:
            result = await scanner.scan()
            state.update(result)
            state["status"] = "ready"
            state["last_scan"] = datetime.now(timezone.utc).isoformat()
            state["last_error"] = None
        except Exception as exc:
            state["status"] = "error"
            state["last_error"] = str(exc)[:500]
        return state

async def scan_loop():
    while True:
        await run_scan()
        await asyncio.sleep(300)

@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(scan_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass

app = FastAPI(title="Crypto Short Intelligence Scanner", version="1.0.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")

@app.get("/")
async def home():
    return FileResponse(BASE / "static" / "index.html")

@app.get("/api/health")
async def health():
    return {"ok": True, "service": "crypto-short-intelligence-scanner"}

@app.get("/api/status")
async def status():
    return {k: v for k, v in state.items() if k != "top5"}

@app.get("/api/top5")
async def top5():
    return {"top5": state["top5"], "status": state["status"], "last_scan": state["last_scan"], "last_error": state["last_error"]}

@app.post("/api/scan")
async def manual_scan():
    return await run_scan()
