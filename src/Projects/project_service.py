import sqlite3
from datetime import datetime, timezone
from src.auth import require_authenticated,require_leader
from src.db import transaction

def create_project(
    conn,
    current_user,
    name,
    description
):
    leader = require_leader(current_user)
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Project name is required.")
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    with transaction(conn):
        cur = conn.execute(
            """
            INSERT INTO projects (owner_id, name, description, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (leader["id"], clean_name, description.strip(), created_at),
        )
        project_id = int(cur.lastrowid)

    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return dict(row)

def update_project(
    conn,
    current_user,
    project_id,
    name,
    description
):
    require_leader(current_user)
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Project name is required.")

    with transaction(conn):
        cur = conn.execute(
            "UPDATE projects SET name = ?, description = ? WHERE id = ?",
            (clean_name, description.strip(), project_id),
        )
        if cur.rowcount == 0:
            raise ValueError(f"Project {project_id} not found.")

    row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return dict(row)

def delete_project(
    conn,
    current_user,
    project_id,
):
    require_leader(current_user)
    with transaction(conn):
        cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
        if cur.rowcount == 0:
            raise ValueError(f"Project {project_id} not found.")
    return {"deleted": True, "project_id": project_id}

def get_project_progress(
    conn,
    current_user,
    project_id
):
    require_authenticated(current_user)
    if conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
        raise ValueError(f"Project {project_id} not found.")

    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total,
            COALESCE(SUM(CASE WHEN status = 'TODO' THEN 1 ELSE 0 END), 0) AS todo_count,
            COALESCE(SUM(CASE WHEN status = 'DOING' THEN 1 ELSE 0 END), 0) AS doing_count,
            COALESCE(SUM(CASE WHEN status = 'DONE' THEN 1 ELSE 0 END), 0) AS done_count
        FROM tasks
        WHERE project_id = ?
        """,
        (project_id,),
    ).fetchone()

    total = int(row["total"])
    done_count = int(row["done_count"])
    completion_pct = round((done_count / total) * 100, 1) if total > 0 else 0.0

    return {
        "project_id": project_id,
        "total": total,
        "counts": {
            "TODO": int(row["todo_count"]),
            "DOING": int(row["doing_count"]),
            "DONE": done_count,
        },
        "completion_pct": completion_pct,
    }

def get_project_history(
    conn,
    current_user,
    project_id
):
    require_leader(current_user)
    if conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
        raise ValueError(f"Project {project_id} not found.")

    rows = conn.execute(
        """
        SELECT h.id, h.task_id, t.title AS task_title,
               h.old_status, h.new_status, h.changed_at
        FROM task_history h
        JOIN tasks t ON t.id = h.task_id
        WHERE t.project_id = ?
        ORDER BY h.changed_at DESC, h.id DESC
        """,
        (project_id,),
    ).fetchall()
    return [dict(r) for r in rows]