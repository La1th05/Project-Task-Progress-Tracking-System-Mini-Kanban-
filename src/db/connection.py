import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "DataBase" / "Task & Progress Tracking System (Mini Kanban).sqlite"
DEFAULT_DB_PATH = DB_PATH
DB_SCHEMA_PATH = ROOT_DIR / "DataBase" / "Task & Progress Tracking System (Mini Kanban).sql"

def get_connection(db_path=DB_PATH):
    #connect to the database
    conn=sqlite3.connect(db_path)
    #retrive the data with their name rather than as tuples
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(conn,schema_path=DB_SCHEMA_PATH):
    schema_sql= Path(schema_path).read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()

@contextmanager
def transaction(conn):
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise