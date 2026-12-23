"""Transport only. Each Gradio event uses a short-lived HTTP client."""

import os
import httpx


class APIError(Exception):
    def __init__(self, status, message):
        self.status = status
        super().__init__(message)


def connect():
    return httpx.Client(
        base_url=os.getenv("PYBLAZE_API", "http://127.0.0.1:7860").rstrip("/"),
        timeout=8,
        trust_env=False,
    )


def call(client, session, method, path, body=None, params=None):
    headers = {"X-Session-Token": session["token"]} if session.get("token") else {}
    try:
        response = client.request(
            method, "/api/" + path, json=body, params=params, headers=headers
        )
    except httpx.HTTPError as exc:
        raise APIError(
            0, "Cannot reach the API. Check the server and refresh before retrying."
        ) from exc
    try:
        data = response.json()
    except ValueError:
        data = None
    if not response.is_success:
        detail = data.get("detail") if isinstance(data, dict) else None
        if response.status_code >= 500:
            detail = "The server could not complete this request. Please refresh and try again."
        if not isinstance(detail, str):
            detail = "Check the form fields and try again."
        raise APIError(response.status_code, detail)
    if data is None or (
        method == "DELETE" and not (isinstance(data, dict) and data.get("deleted"))
    ):
        raise APIError(502, "No confirmation from the API. Refresh to check the latest data.")
    return data
