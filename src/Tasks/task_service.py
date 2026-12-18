import sqlite3
from datetime import date, datetime, timezone
from src.auth import require_leader,require_authenticated
from src.db import transaction
from typing import Optional
VALID_STATUSES = ("TODO", "DOING", "DONE")
VALID_PRIORITIES = ("LOW", "MEDIUM", "HIGH")


def _validate_task_fields(title,
                          status,
                          priority,
                          deadline):
    clean_title=title.strip()
    if not clean_title:
        raise ValueError("Title is required.")
    clean_status=status.strip()
    if clean_status not in VALID_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(VALID_STATUSES)}.")
    clean_priority=priority.strip()
    if clean_priority not in VALID_PRIORITIES:
        raise ValueError(f"Priority must be one of: {', '.join(VALID_PRIORITIES)}.")
    clean_deadline=deadline.strip()
    try:
        date.fromisoformat(clean_deadline)
    except ValueError as exc:
        raise ValueError("Deadline must be a valid date in YYYY-MM-DD format.") from exc
    
    return clean_title,clean_status,clean_priority,clean_deadline

def _verify_project_and_assignee(
    conn,
    project_id,
    assignee_id
):
    if conn.execute("SELECT 1 FROM projects WHERE id = ?", (project_id,)).fetchone() is None:
        raise ValueError(f"Project {project_id} not found.")
    
    if conn.execute("SELECT 1 FROM users WHERE id = ?", (assignee_id,)).fetchone() is None:
            raise ValueError(f"Assignee user {assignee_id} not found.")

def get_task_by_id(conn,current_user,task_id):
    require_authenticated(current_user)
    row=conn.execute(
        """
        SELECT t.id, t.project_id, t.assignee_id, u.full_name AS assignee_name,
               t.title, t.description, t.status, t.priority, t.deadline
        FROM tasks t
        LEFT JOIN users u ON u.id = t.assignee_id
        WHERE t.id = ?
        """,
        (task_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Task {task_id} not found.")
    return dict(row)

def create_task(conn: sqlite3.Connection,
    current_user,
    project_id,
    title,
    deadline,
    assignee_id,
    priority= "MEDIUM",
    status = "TODO",
    description= ""):
    user=require_authenticated(current_user)
    clean_title, clean_status, clean_priority, clean_deadline = _validate_task_fields(
        title=title,
        status=status,
        priority=priority,
        deadline=deadline,
    )
    if assignee_id is None:
        raise ValueError("Assignee is required.")
    _verify_project_and_assignee(conn,project_id,assignee_id)
    
    with transaction(conn):
        cur=conn.execute(
            """
            INSERT INTO tasks (project_id, assignee_id, title, description, status, priority, deadline)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,(
                project_id,
                assignee_id,
                clean_title,
                description.strip(),
                clean_status,
                clean_priority,
                clean_deadline,
            ),
        )
        task_id=int(cur.lastrowid)
        return get_task_by_id(conn,user,task_id)
def update_task(conn,
                current_user,
                task_id,
                title: Optional[str] = None,
                description: Optional[str] = None,
                assignee_id: Optional[int] = None,
                status: Optional[str] = None,
                priority: Optional[str] = None,
                deadline: Optional[str] = None,):
    user=require_authenticated(current_user)
    existing=get_task_by_id(conn,user,task_id)
    new_title= existing["title"] if title is None else title
    new_description= existing["description"] if description is None else description
    new_assignee_id= existing["assignee_id"] if assignee_id is None else assignee_id
    new_status= existing["status"] if status is None else status
    new_priority= existing["priority"] if priority is None else priority
    new_deadline = existing["deadline"] if deadline is None else deadline
    
    clean_title, clean_status, clean_priority, clean_deadline = _validate_task_fields(
        title=new_title,
        status=new_status,
        priority=new_priority,
        deadline=new_deadline,
    )
    _verify_project_and_assignee(conn, existing["project_id"], new_assignee_id)
    
    old_status = existing["status"]
    changed_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    
    with transaction(conn):
        conn.execute(
            """
            UPDATE tasks
            SET title = ?, description = ?, assignee_id = ?,
                status = ?, priority = ?, deadline = ?
            WHERE id = ?
            """,
            (
                clean_title,
                new_description,
                new_assignee_id,
                clean_status,
                clean_priority,
                clean_deadline,
                task_id,
            ),
        )
        if old_status != clean_status:
            conn.execute(
                """
                INSERT INTO task_history (task_id, old_status, new_status, changed_at)
                VALUES (?, ?, ?, ?)
                """,
                (task_id, old_status, clean_status, changed_at),
            )

    return get_task_by_id(conn, user, task_id)

def move_task_status(conn,current_user,task_id,new_status):
    return update_task(conn,current_user,task_id=task_id,status=new_status)

def delete_task(conn,current_user,task_id):
    require_leader(current_user)
    with transaction(conn):
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        if cur.rowcount == 0:
            raise ValueError(f"Task {task_id} not found.")
    return {"deleted": True, "task_id": task_id}