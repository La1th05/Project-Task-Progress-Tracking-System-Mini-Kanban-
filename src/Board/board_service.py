import sqlite3
from src.auth import require_authenticated,VALID_ROLES
from src.Projects import get_project_progress
from typing import Optional
VALID_STATUSES = ("TODO", "DOING", "DONE")
VALID_PRIORITIES = ("LOW", "MEDIUM", "HIGH")
VALID_SORT_ORDERS = ("ASC", "DESC")

def list_visible_projects(conn,current_user):
    #shows all the projects visible to the singed-in user
    user = require_authenticated(current_user)
    if user["role"] == "Project Leader":
        rows = conn.execute(
        """
        SELECT p.id, p.owner_id, p.name, p.description, p.created_at,
               u.full_name AS owner_name
        FROM projects p
        JOIN users u ON u.id = p.owner_id
        ORDER BY p.created_at DESC, p.id DESC
        """
    ).fetchall()
    else:
        rows =conn.execute(
            """
            SELECT DISTINCT p.id, p.owner_id, p.name, p.description, p.created_at,
                            u.full_name AS owner_name
            FROM projects p
            JOIN users u ON u.id = p.owner_id
            JOIN tasks t ON t.project_id = p.id
            WHERE t.assignee_id = ?
            ORDER BY p.created_at DESC, p.id DESC
            """,
            (user["id"],),
        ).fetchall()
        
    return [dict(row) for row in rows]

def _ensure_project_accessible(conn,user,project_id):
    project=conn.execute(
        "SELECT id, owner_id, name, description, created_at FROM projects WHERE id = ?",
        (project_id,),
    ).fetchone()
    if project is None:
        raise ValueError(f"Project {project_id} not found.")
    if user["role"]!= "Project Leader":
        assigned = conn.execute(
            "SELECT 1 FROM tasks WHERE project_id = ? AND assignee_id = ? LIMIT 1",
            (project_id, user["id"]),
        ).fetchone()
        if assigned is None:
            raise ValueError("You do not have access to this project.")

    return dict(project)

def get_kanban_board(conn,
                     current_user,
                     project_id,
                     search_title: Optional[str] = None,
                    status: Optional[str] = None,
                    priority: Optional[str] = None,
                    assignee_id: Optional[int] = None,
                     sort_order="ASC"):
    user= require_authenticated(current_user)
    project = _ensure_project_accessible(conn, user, project_id)
    
    order_dir= sort_order.strip().upper()
    if order_dir not in VALID_SORT_ORDERS:
        raise ValueError("sort_order must be 'ASC' or 'DESC'.")
    clauses = ["t.project_id = ?"]
    params = [project_id]
    
    if search_title and search_title.strip():
        clauses.append("lower(t.title) LIKE ?")
        params.append(f"%{search_title.strip().lower()}%")
    if status:
        clean_status = status.strip().upper()
        if clean_status not in VALID_STATUSES:
            raise ValueError(f"Invalid status filter '{status}'.")
        clauses.append("t.status = ?")
        params.append(clean_status)

    if priority:
        clean_priority = priority.strip().upper()
        if clean_priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority filter '{priority}'.")
        clauses.append("t.priority = ?")
        params.append(clean_priority)

    if assignee_id is not None:
        clauses.append("t.assignee_id = ?")
        params.append(assignee_id)
    where_sql=" AND ".join(clauses)
    query= f"""
        SELECT t.id, t.project_id, t.assignee_id, u.full_name AS assignee_name,
               t.title, t.description, t.status, t.priority, t.deadline
        FROM tasks t
        LEFT JOIN users u ON u.id = t.assignee_id
        WHERE {where_sql}
        ORDER BY t.deadline {order_dir}, t.id ASC
    """
    rows=conn.execute(query,params).fetchall()
    tasks=[dict(r) for r in rows]
    columns ={"TODO": [], "DOING": [], "DONE": []}
    for task in tasks:
        columns[task["status"]].append(task)
        
    progress = get_project_progress(conn, user, project_id)
    return {
        "project": project,
        "progress": progress,
        "columns": columns,
        "tasks": tasks,
    }