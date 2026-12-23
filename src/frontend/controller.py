"""Translate UI events into the team's API contract. No direct database access."""

from datetime import date
from src.frontend.client import APIError, call, connect

STATES = ("TODO", "DOING", "DONE")
PRIORITIES = ("HIGH", "MEDIUM", "LOW")
FILTERS = ("search_title", "priority", "assignee_id", "status", "sort_order")


def identifier(value):
    if not str(value).isascii() or not str(value).isdigit() or int(value) < 1:
        raise APIError(422, "Please select a valid item.")
    return int(value)


def required(data, key, label):
    value = str(data.get(key, "")).strip()
    if not value:
        raise APIError(422, f"{label} is required.")
    return value


def task_fields(data):
    deadline = required(data, "deadline", "Due date")
    try:
        if date.fromisoformat(deadline).isoformat() != deadline:
            raise ValueError
    except ValueError as exc:
        raise APIError(422, "Enter a valid due date.") from exc
    if data.get("priority") not in PRIORITIES or data.get("status") not in STATES:
        raise APIError(422, "Select a priority and a status.")
    return dict(
        title=required(data, "title", "Title"),
        description=data.get("description", "").strip(),
        status=data["status"],
        priority=data["priority"],
        deadline=deadline,
        assignee_id=identifier(data.get("assignee_id")),
    )


def transition(client, state, event):
    """Use only server state for identity, role and current project."""
    action = event["action"]
    data = event.get("data") or {}
    if action == "logout":
        try:
            call(client, state, "POST", "auth/logout")
        finally:
            state.clear()
        return "Signed out."
    if action == "login" and not state.get("user"):
        payload = {
            "email": required(data, "email", "Email"),
            "password": data.get("password", ""),
        }
        if action == "register" and not state.get("user"):
            payload = {
                "full_name": required(data, "full_name", "Full name"),
                "email": required(data, "email", "Email"),
                "role": data.get("role") or "Team Member",
                "password": data.get("password", ""),
            }
            if "@" not in payload["email"] or "." not in payload["email"].split("@")[-1]:
                raise APIError(422, "Enter a valid email address.")
            if payload["role"] not in ("Project Leader", "Team Member"):
                raise APIError(422, "Select a valid role.")
            if len(payload["password"]) < 6:
                raise APIError(422, "Password must be at least 6 characters long.")
            result = call(client, {}, "POST", "auth/register", payload)
            user = result["user"]
            state.update(
                user=user,
                token=result["token"],
                page=user.get(
                    "redirect_to",
                    "dashboard" if user["role"] == "Project Leader" else "board",
                ),
                filters={},
                project=None,
            )
            return "Account created."
        if not payload["password"]:
            raise APIError(422, "Password is required.")
        result = call(client, {}, "POST", "auth/login", payload)
        user = result["user"]
        state.update(
            user=user, token=result["token"], page=user["redirect_to"], filters={}, project=None
        )
        return ""
    if not state.get("user"):
        raise APIError(401, "Please sign in again.")
    leader = state["user"]["role"] == "Project Leader"
    if action in {"dashboard", "save_project", "delete_project", "delete_task"} and not leader:
        raise APIError(403, "This action is restricted to project leaders.")
    pid = state["project"]
    if action == "refresh":
        return "Workspace updated."
    if action in ("board", "dashboard", "select"):
        if action == "select":
            state["project"] = identifier(data["id"])
        else:
            state["page"] = action
        state["filters"] = {}
        return ""
    if action in ("filter", "reset"):
        state["filters"] = (
            {k: data[k].strip() for k in FILTERS if data.get(k)} if action == "filter" else {}
        )
        return ""
    if action == "save_project":
        values = dict(
            name=required(data, "name", "Project name"),
            description=data.get("description", "").strip(),
        )
        if data.get("id"):
            if identifier(data["id"]) != pid:
                raise APIError(409, "Refresh before editing this project.")
            call(client, state, "PUT", f"projects/{pid}", values)
            return "Project updated."
        result = call(client, state, "POST", "projects", values)
        state.update(project=result["id"], filters={}, page="dashboard")
        return "Project created."
    if not pid:
        raise APIError(422, "Select a project first.")
    if action == "delete_project":
        if identifier(data["id"]) != pid:
            raise APIError(409, "Refresh before deleting this project.")
        call(client, state, "DELETE", f"projects/{pid}")
        state.update(project=None, filters={}, page="dashboard")
        return "Project deleted."
    if action == "save_task":
        values = task_fields(data)
        if data.get("id"):
            task_id = identifier(data["id"])
            call(client, state, "PUT", f"tasks/{task_id}", values)
            return "Task saved."
        call(client, state, "POST", "tasks", dict(project_id=pid, **values))
        state["filters"] = {}
        return "Task created."
    if action == "move":
        if data.get("status") not in STATES:
            raise APIError(422, "Choose one of the three board columns.")
        call(client, state, "PUT", f"tasks/{identifier(data['id'])}", {"status": data["status"]})
        return "Task moved."
    if action == "delete_task":
        call(client, state, "DELETE", f"tasks/{identifier(data['id'])}")
        return "Task deleted."
    raise APIError(422, "Unknown action. Refresh and try again.")


def snapshot(client, state):
    """The board's progress is for the entire project, regardless of active filters."""
    projects = call(client, state, "GET", "projects")
    if not projects:
        state.update(project=None, filters={})
        return {"projects": [], "project": None}
    current = next((p for p in projects if p["id"] == state["project"]), None)
    if current is None:
        current = projects[0]
        state.update(project=current["id"], filters={})
    pid = current["id"]
    board = call(client, state, "GET", f"projects/{pid}/board", params=state["filters"])
    view = dict(
        projects=projects,
        project=current,
        **{k: board[k] for k in ("columns", "progress", "tasks")},
    )
    if state["page"] == "dashboard" and state["user"]["role"] == "Project Leader":
        view["history"] = call(client, state, "GET", f"projects/{pid}/history")
    else:
        try:
            view["users"] = call(client, state, "GET", "users")
        except APIError as exc:
            if exc.status not in (500, 502, 503, 504):
                raise
            # Keep the board usable when an older team API cannot list users.
            known = {state["user"]["id"]: state["user"]["full_name"]}
            for task in board["tasks"]:
                if task["assignee_id"] and task["assignee_name"]:
                    known[task["assignee_id"]] = task["assignee_name"]
            view["users"] = [{"id": k, "full_name": v} for k, v in known.items()]
            view["warning"] = (
                "The user directory is unavailable. Only you and visible assignees are listed."
            )
    return view


def handle(previous, event):
    """Separate a rejected save from a successful write followed by a failed refresh."""
    state = previous.copy()
    notice = error = ""
    with connect() as client:
        try:
            notice = transition(client, state, event)
        except APIError as exc:
            if exc.status == 401:
                state.clear()
            error = str(exc)
        except (KeyError, TypeError, AttributeError, ValueError):
            error = "Invalid response or input. Check the connection and try again."
        if not state:
            return {}, dict(error=error, notice=notice)
        try:
            view = snapshot(client, state)
            state["last_view"] = view
        except APIError as exc:
            if exc.status == 401:
                return {}, dict(error="Your session ended. Please sign in again.")
            cached = state.get("last_view")
            if (
                exc.status in (0, 500, 502, 503, 504)
                and not notice
                and cached
                and event.get("action") in ("save_task", "save_project", "move")
            ):
                view = dict(
                    cached, warning="Showing the last loaded board. Refresh before retrying."
                )
            else:
                view = dict(unavailable=True, project=None, projects=[])
            error = f"{notice} {exc}".strip()
            notice = ""
        except (KeyError, TypeError):
            view = dict(unavailable=True, project=None, projects=[])
            error = "Unexpected data from the API. Please refresh."
    return state, dict(**view, notice=notice, error=error)
