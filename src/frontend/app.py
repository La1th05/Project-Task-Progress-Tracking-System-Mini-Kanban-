"""Gradio presentation layer. Template values are HTML-escaped by Jinja."""

from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

import gradio as gr
from jinja2 import Environment, FileSystemLoader

from src.frontend.controller import handle, PRIORITIES, STATES

HERE = Path(__file__).resolve().parent
templates = Environment(
    loader=FileSystemLoader(HERE / "templates"),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)
templates.filters["initials"] = lambda name: "".join(s[0].upper() for s in name.split()[:2])
templates.filters["shortdate"] = lambda value: (
    date.fromisoformat(value).strftime("%b %d").replace(" 0", " ")
)
templates.filters["timestamp"] = lambda value: (
    datetime.fromisoformat(value)
    .replace(tzinfo=timezone.utc)
    .astimezone()
    .strftime("%b %d, %Y · %H:%M")
)


def create_ui(local_demo=False):
    def render(state, view):
        user = state.get("user")
        return templates.get_template("workspace.html").render(
            session=state,
            user=user,
            leader=user and user["role"] == "Project Leader",
            local_demo=local_demo,
            today=date.today().isoformat(),
            states=STATES,
            priorities=PRIORITIES,
            version=uuid4().hex,
            **view,
        )

    def on_action(state, evt: gr.EventData):
        new_state, view = handle(state, evt.payload)
        return new_state, render(new_state, view)

    with gr.Blocks(title="PyBlaze · Mini Kanban", analytics_enabled=False) as ui:
        # The session token stays on the Python side, separate for each page session.
        session = gr.State({})
        workspace = gr.HTML(
            value=render({}, {}),
            elem_id="pyblaze",
            apply_default_css=False,
            js_on_load=(HERE / "actions.js").read_text(encoding="utf-8"),
        )
        workspace.click(
            on_action,
            inputs=session,
            outputs=[session, workspace],
            show_progress="hidden",
            api_visibility="private",
            concurrency_limit=8,
        )
    return ui


def ui_settings():
    return dict(
        css=(HERE / "style.css").read_text(encoding="utf-8"),
        theme=gr.themes.Base(font=["Arial", "sans-serif"]),
        footer_links=[],
        show_error=False,
        ssr_mode=False,
    )
