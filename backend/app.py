"""Hugging Face Spaces entrypoint (Gradio SDK + FastAPI mount on port 7860)."""
from __future__ import annotations

import os
import subprocess
import sys

import gradio as gr
import uvicorn

# Hugging Face Spaces runs behind a single reverse proxy; trust 1 hop by default.
os.environ.setdefault("BRANDSHIELD_TRUST_PROXY", "true")
os.environ.setdefault("BRANDSHIELD_TRUSTED_PROXY_HOPS", "1")

from app.main import app as fastapi_app


def _ensure_playwright_chromium() -> None:
    try:
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            check=False,
            timeout=180,
        )
    except Exception:
        pass


_ensure_playwright_chromium()

with gr.Blocks(title="BrandShield Intelligence Backend") as demo:
    gr.Markdown(
        "# BrandShield Intelligence API\n"
        "Backend REST API is mounted on this Space. "
        "Check `/health` or `/api/docs` for endpoints."
    )

app = gr.mount_gradio_app(fastapi_app, demo, path="/")

if __name__ == "__main__":
    port = int(os.getenv("PORT", "7860"))
    uvicorn.run(app, host="0.0.0.0", port=port)
