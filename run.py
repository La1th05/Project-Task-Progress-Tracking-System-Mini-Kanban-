"""One local URL for the UI and API. No public Gradio share link."""

import os

os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
os.environ.setdefault("HF_HUB_OFFLINE", "1")

import webbrowser
from threading import Timer

import gradio as gr
import uvicorn

from src.frontend.app import create_ui, ui_settings


def main():
    port = int(os.getenv("PYBLAZE_PORT", "7860"))
    url = f"http://127.0.0.1:{port}"
    external_api = bool(os.getenv("PYBLAZE_API"))
    if external_api:
        from fastapi import FastAPI

        app = FastAPI()
    else:
        from DataBase.seed import initialize
        from src.api.api import app

        initialize()
        os.environ["PYBLAZE_API"] = url
    app = gr.mount_gradio_app(
        app, create_ui(local_demo=not external_api), path="/", server_port=port, **ui_settings()
    )
    print("PyBlaze  " + url, flush=True)
    if os.getenv("PYBLAZE_OPEN") == "1":
        Timer(1.6, webbrowser.open, args=[url]).start()
    uvicorn.run(app, host="127.0.0.1", port=port, access_log=False)


if __name__ == "__main__":
    main()
