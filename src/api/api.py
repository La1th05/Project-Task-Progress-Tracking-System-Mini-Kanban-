from __future__ import annotations

import secrets
from typing import Any, Dict, NoReturn, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from src.auth import auth_service
from src.Board import board_service
from src.db.connection import get_connection
from src.Projects import project_service
from src.Tasks import task_service

app = FastAPI(title="PyBlaze Mini Kanban API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory MVP session store: token -> sanitized user dict
SESSIONS: Dict[str, Dict[str, Any]] = {}


def raise_http_error(exc: Exception, *, default_status: int = 422) -> NoReturn:
    """Map Tier-2 domain errors to HTTP status codes expected by the frontend."""
    detail = str(exc) or "Request could not be completed."
    if isinstance(exc, PermissionError):
        raise HTTPException(status_code=403, detail=detail) from exc
    if isinstance(exc, LookupError):
        raise HTTPException(status_code=404, detail=detail) from exc

    msg = detail.lower()
    if default_status == 401:
        status_code = 401
    elif "already exists" in msg:
        status_code = 409
    elif "not found" in msg:
        status_code = 404
    elif any(
        term in msg
        for term in ("restricted to project leader", "permission", "forbidden", "restricted", "unauthorized")
    ):
        status_code = 403
    else:
        status_code = default_status



def get_current_user(x_session_token: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    user = SESSIONS.get(x_session_token or "")
    if not user:
        raise HTTPException(status_code=401, detail="Invalid or missing session token.")
    return user


class LoginPayload(BaseModel):
    email: str
    password: str

class RegisterPayload(BaseModel):
    full_name: str
    email: str
    password: str
    role: str = auth_service.ROLE_MEMBER

class ProjectPayload(BaseModel):
    name: str
    description: str = ""


class TaskCreatePayload(BaseModel):
    project_id: int
    assignee_id: int
    title: str
    description: str = ""
    status: str = "TODO"
    priority: str = "MEDIUM"
    deadline: str


class TaskUpdatePayload(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    assignee_id: Optional[int] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    deadline: Optional[str] = None


@app.post("/api/auth/login")
def api_login(payload: LoginPayload) -> Dict[str, Any]:
    conn = get_connection()
    try:
        user = dict(auth_service.login(conn, payload.email, payload.password))
        user.setdefault(
            "redirect_to",
            "dashboard" if user.get("role") == "Project Leader" else "board",
        )
        token = secrets.token_hex(24)
        SESSIONS[token] = user
        return {"token": token, "user": user}
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc, default_status=401)
    finally:
        conn.close()

@app.post("/api/auth/register", status_code=201)
def api_register(payload: RegisterPayload) -> Dict[str, Any]:
    """Register a new user account and start an authenticated session."""
    conn = get_connection()
    try:
        user = dict(
            auth_service.register_user(
                conn,
                full_name=payload.full_name,
                email=payload.email.strip().lower(),
                role=payload.role,
                password=payload.password,
            )
        )
        user.setdefault(
            "redirect_to",
            "dashboard" if user.get("role") == auth_service.ROLE_LEADER else "board",
        )
        token = secrets.token_hex(24)
        SESSIONS[token] = user
        return {"token": token, "user": user}
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc, default_status=422)
    finally:
        conn.close()


@app.post("/api/auth/logout")
def api_logout(x_session_token: Optional[str] = Header(default=None)) -> Dict[str, bool]:
    if x_session_token:
        SESSIONS.pop(x_session_token, None)
    return {"logged_out": True}


@app.get("/api/users")
def api_list_users(user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        return auth_service.list_users(conn, user)
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.get("/api/projects")
def api_list_projects(user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        return board_service.list_visible_projects(conn, user)
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.post("/api/projects", status_code=201)
def api_create_project(payload: ProjectPayload, user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        return project_service.create_project(conn, user, payload.name, payload.description)
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()



@app.put("/api/projects/{project_id}")
def api_update_project(project_id: int, payload: ProjectPayload, user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        return project_service.update_project(conn, user, project_id, payload.name, payload.description)
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.delete("/api/projects/{project_id}")
def api_delete_project(project_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        result = project_service.delete_project(conn, user, project_id)
        if isinstance(result, dict) and "deleted" in result:
            return result
        return {"deleted": True if result is None else bool(result)}
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/board")
def api_get_board(
    project_id: int,
    search_title: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    assignee_id: Optional[int] = None,
    sort_order: str = "ASC",
    user: Dict[str, Any] = Depends(get_current_user),
) -> Any:
    conn = get_connection()
    try:
        return board_service.get_kanban_board(
            conn, user, project_id, search_title, status, priority, assignee_id, sort_order
        )
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.get("/api/projects/{project_id}/history")
def api_get_history(project_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        return project_service.get_project_history(conn, user, project_id)
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.post("/api/tasks", status_code=201)
def api_create_task(payload: TaskCreatePayload, user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        return task_service.create_task(
            conn,
            user,
            project_id=payload.project_id,
            title=payload.title,
            deadline=payload.deadline,
            assignee_id=payload.assignee_id,
            priority=payload.priority,
            status=payload.status,
            description=payload.description,
        )
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.put("/api/tasks/{task_id}")
def api_update_task(task_id: int, payload: TaskUpdatePayload, user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        return task_service.update_task(
            conn,
            user,
            task_id=task_id,
            title=payload.title,
            description=payload.description,
            assignee_id=payload.assignee_id,
            status=payload.status,
            priority=payload.priority,
            deadline=payload.deadline,
        )
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()


@app.delete("/api/tasks/{task_id}")
def api_delete_task(task_id: int, user: Dict[str, Any] = Depends(get_current_user)) -> Any:
    conn = get_connection()
    try:
        result = task_service.delete_task(conn, user, task_id)
        if isinstance(result, dict) and "deleted" in result:
            return result
        return {"deleted": True if result is None else bool(result)}
    except (ValueError, PermissionError, LookupError) as exc:
        raise_http_error(exc)
    finally:
        conn.close()