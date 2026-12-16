from __future__ import annotations

from pathlib import Path

from src.auth.auth_service import ROLE_LEADER, ROLE_MEMBER, register_user
from src.db.connection import DEFAULT_DB_PATH, get_connection, init_db
from src.Projects import create_project
from src.Tasks import create_task, move_task_status


def seed_database(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Recreate the SQLite database from schema.sql and insert Stage 2 seed data."""
    if db_path.exists():
        db_path.unlink()

    conn = get_connection(db_path)
    try:
        init_db(conn)

        laith = register_user(conn, "Laith Bassam Mahmoud Jaber", "2300908020@st.aabu.edu.jo", "Leader123!", ROLE_LEADER)
        fares = register_user(conn, "Fares Jihad Rajab Al-Natsheh", "2300908018@st.aabu.edu.jo", "Member123!", ROLE_MEMBER)
        mashhour = register_user(conn, "Mashhour Rami Mashhour Abu Sneneh", "2350908014@st.aabu.edu.jo", "Member123!", ROLE_MEMBER)
        qusai = register_user(conn, "Qusai Riyad Shafiq Abu Khalil", "2350908018@st.aabu.edu.jo", "Member123!", ROLE_MEMBER)
        ziad = register_user(conn, "Ziad Fadi Ata Al-Buraissi", "2300908093@st.aabu.edu.jo", "Member123!", ROLE_MEMBER)

        project = create_project(
            conn,
            current_user=laith,
            name="Mini Kanban MVP",
            description="Software Engineering Course Project across 4 Weekly Phases",
        )
        pid = project["id"]

        t1 = create_task(conn, laith, pid, "Submit Mini-SRS & Use Case Diagram", "2026-11-24", mashhour["id"], "HIGH", "DOING", "Phase 1 analysis deliverable")
        move_task_status(conn, laith, t1["id"], "DONE")

        create_task(conn, laith, pid, "Design 3-Tier Architecture & 4-Table ER", "2026-12-01", fares["id"], "HIGH", "DOING", "Phase 2 architecture deliverable")
        create_task(conn, laith, pid, "Create 3-Screen UI Mockups", "2026-12-01", qusai["id"], "MEDIUM", "DOING", "Phase 2 wireframe deliverable")
        create_task(conn, laith, pid, "Implement Backend CRUD & Business Logic", "2026-12-08", laith["id"], "HIGH", "TODO", "Phase 3 core coding deliverable")
        create_task(conn, laith, pid, "Write Pytest Unit Tests & User Guide", "2026-12-08", ziad["id"], "MEDIUM", "TODO", "Phase 3 and 4 QA deliverable")

        print(f"Database seeded successfully at: {db_path}")
    finally:
        conn.close()


if __name__ == "__main__":
    seed_database()