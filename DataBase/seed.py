from __future__ import annotations

from pathlib import Path

from src.auth.auth_service import ROLE_LEADER, ROLE_MEMBER, register_user
from src.db.connection import DEFAULT_DB_PATH, get_connection, init_db
from src.Projects import create_project
from src.Tasks import create_task, move_task_status


def seed_database(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Recreate the SQLite database from schema.sql and insert Stage 2 seed data."""
    db_path = Path(db_path)
    if db_path.exists():
        db_path.unlink()

    conn = get_connection(db_path)
    try:
        init_db(conn)

        laith = register_user(conn, "Laith Bassam Mahmoud Jaber", "2300908020@st.aabu.edu.jo", role=ROLE_LEADER, password="Leader123!")
        fares = register_user(conn, "Fares Jihad Rajab Al-Natsheh", "2300908018@st.aabu.edu.jo", role=ROLE_MEMBER, password="Member123!")
        mashhour = register_user(conn, "Mashhour Rami Mashhour Abu Sneneh", "2350908014@st.aabu.edu.jo", role=ROLE_MEMBER, password="Member123!")
        qusai = register_user(conn, "Qusai Riyad Shafiq Abu Khalil", "2350908018@st.aabu.edu.jo", role=ROLE_MEMBER, password="Member123!")
        ziad = register_user(conn, "Ziad Fadi Ata Al-Buraissi", "2300908093@st.aabu.edu.jo", role=ROLE_MEMBER, password="Member123!")

        project = create_project(
            conn,
            current_user=laith,
            name="Mini Kanban MVP",
            description="Software Engineering Course Project across 4 Weekly Phases",
        )
        pid = project["id"]

        t1 = create_task(
            conn,
            laith,
            project_id=pid,
            title="Submit Mini-SRS & Use Case Diagram",
            deadline="2026-11-24",
            assignee_id=mashhour["id"],
            priority="HIGH",
            status="DOING",
            description="Phase 1 analysis deliverable",
        )
        move_task_status(conn, laith, t1["id"], "DONE")

        create_task(
            conn,
            laith,
            project_id=pid,
            title="Design 3-Tier Architecture & 4-Table ER",
            deadline="2026-12-01",
            assignee_id=fares["id"],
            priority="HIGH",
            status="DOING",
            description="Phase 2 architecture deliverable",
        )
        create_task(
            conn,
            laith,
            project_id=pid,
            title="Create 3-Screen UI Mockups",
            deadline="2026-12-01",
            assignee_id=qusai["id"],
            priority="MEDIUM",
            status="DOING",
            description="Phase 2 wireframe deliverable",
        )
        create_task(
            conn,
            laith,
            project_id=pid,
            title="Implement Backend CRUD & Business Logic",
            deadline="2026-12-08",
            assignee_id=laith["id"],
            priority="HIGH",
            status="TODO",
            description="Phase 3 core coding deliverable",
        )
        create_task(
            conn,
            laith,
            project_id=pid,
            title="Write Pytest Unit Tests & User Guide",
            deadline="2026-12-08",
            assignee_id=ziad["id"],
            priority="MEDIUM",
            status="TODO",
            description="Phase 3 and 4 QA deliverable",
        )

        print(f"Database seeded successfully at: {db_path}")
    finally:
        conn.close()


def initialize(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create and seed the database if it is missing or has no user accounts."""
    db_path = Path(db_path)
    if not db_path.exists() or db_path.stat().st_size == 0:
        seed_database(db_path)
        return

    conn = get_connection(db_path)
    try:
        has_users_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'"
        ).fetchone()
        user_count = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] if has_users_table else 0
    finally:
        conn.close()

    if user_count == 0:
        seed_database(db_path)


if __name__ == "__main__":
    seed_database()