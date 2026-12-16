import importlib.util
import sqlite3
import sys
from pathlib import Path
from typing import Iterable
import pytest
ROOT = Path(__file__).resolve().parents[1]

def _first_existing(paths: Iterable[Path], label: str) -> Path:
    for path in paths:
        if path.is_file():
            return path
    attempted = '\n'.join((f'  - {p}' for p in paths))
    raise FileNotFoundError(f'Could not locate {label}. Tried:\n{attempted}')

def _load_module(module_name: str, path: Path, aliases: tuple[str, ...]=()):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f'Cannot load {module_name} from {path}')
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    for alias in aliases:
        sys.modules[alias] = module
    spec.loader.exec_module(module)
    return module
DB_PATH = _first_existing([ROOT / 'src/db/connection.py', ROOT / 'db/connection.py', ROOT / 'connection.py'], 'database connection module')
AUTH_PATH = _first_existing([ROOT / 'src/auth/auth_service.py', ROOT / 'auth/auth_service.py', ROOT / 'auth_service.py'], 'authentication service')
PROJECT_PATH = _first_existing([ROOT / 'src/projects/project_service.py', ROOT / 'projects/project_service.py', ROOT / 'project_service.py'], 'project service')
TASK_PATH = _first_existing([ROOT / 'src/tasks/task_service.py', ROOT / 'tasks/task_service.py', ROOT / 'task_service.py'], 'task service')
BOARD_PATH = _first_existing([ROOT / 'src/board/board_service.py', ROOT / 'board/board_service.py', ROOT / 'board_service.py'], 'board service')
SCHEMA_PATH  = _first_existing([ROOT / 'DataBase/Task & Progress Tracking System (Mini Kanban).sql',ROOT / 'DataBase/schema.sql',ROOT / 'database/schema.sql',ROOT / 'schema.sql',ROOT / 'Task & Progress Tracking System (Mini Kanban).sql',],'SQLite schema',)
DB = _load_module('mini_kanban_test_db', DB_PATH, aliases=('db',))
AUTH = _load_module('mini_kanban_test_auth', AUTH_PATH, aliases=('auth',))
PROJECTS = _load_module('mini_kanban_test_projects', PROJECT_PATH, aliases=('Projects', 'projects'))
TASKS = _load_module('mini_kanban_test_tasks', TASK_PATH, aliases=('tasks',))
BOARD = _load_module('mini_kanban_test_board', BOARD_PATH, aliases=('board',))

@pytest.fixture
def conn():
    connection = sqlite3.connect(':memory:')
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    connection.executescript(SCHEMA_PATH.read_text(encoding='utf-8'))
    yield connection
    connection.close()

def _insert_user(conn: sqlite3.Connection, name: str, email: str, role: str) -> dict:
    cursor = conn.execute('INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)', (name, email, 'test-hash', role))
    conn.commit()
    return {'id': cursor.lastrowid, 'full_name': name, 'email': email, 'role': role}

@pytest.fixture
def users(conn):
    leader = _insert_user(conn, 'Project Leader', 'leader@example.com', 'Project Leader')
    member = _insert_user(conn, 'Team Member', 'member@example.com', 'Team Member')
    return {'leader': leader, 'member': member}

@pytest.fixture
def project(conn, users):
    return PROJECTS.create_project(conn, users['leader'], 'Test Project', 'Project used by automated tests')

@pytest.fixture
def task(conn, users, project):
    return TASKS.create_task(conn, users['leader'], project['id'], 'Initial task', '2026-12-20', users['member']['id'], priority='MEDIUM', status='TODO', description='Task fixture')

def test_password_hash_is_salted_and_verifiable():
    first_hash = AUTH.Hash_passwords('StrongPass123')
    second_hash = AUTH.Hash_passwords('StrongPass123')
    assert first_hash != second_hash
    assert AUTH.verfiy_password('StrongPass123', first_hash) is True
    assert AUTH.verfiy_password('WrongPass123', first_hash) is False
    assert 'StrongPass123' not in first_hash

def test_registration_returns_user_without_password_hash(conn):
    user = AUTH.register_user(conn, 'New User', 'new.user@example.com', 'Team Member', 'StrongPass123')
    assert user['email'] == 'new.user@example.com'
    assert user['role'] == 'Team Member'
    assert 'password_hash' not in user

def test_registration_rejects_duplicate_email(conn):
    conn.execute('INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)', ('First User', 'same@example.com', 'existing-hash', 'Team Member'))
    conn.commit()
    with pytest.raises(ValueError, match='already exists'):
        AUTH.register_user(conn, 'Second User', 'same@example.com', 'Team Member', 'AnotherPass123')

def _seed_login_account(conn, email: str, role: str, password: str) -> None:
    password_hash = AUTH.Hash_passwords(password)
    conn.execute('INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)', ('Login Test User', email, password_hash, role))
    conn.commit()

def test_login_accepts_valid_credentials_and_routes_by_role(conn):
    _seed_login_account(conn, 'leader.login@example.com', 'Project Leader', 'StrongPass123')
    logged_in = AUTH.login(conn, 'LEADER.LOGIN@example.com', 'StrongPass123')
    assert logged_in['redirect_to'] == 'dashboard'
    assert 'password_hash' not in logged_in

def test_login_rejects_wrong_password(conn):
    _seed_login_account(conn, 'member.login@example.com', 'Team Member', 'StrongPass123')
    with pytest.raises(ValueError, match='Invalid email or password'):
        AUTH.login(conn, 'member.login@example.com', 'WrongPass123')

def test_team_member_cannot_pass_leader_guard(users):
    with pytest.raises(ValueError, match='Project Leader only'):
        AUTH.require_leader(users['member'])

def test_unauthenticated_user_is_rejected():
    with pytest.raises(ValueError, match='Authentication required'):
        AUTH.require_authenticated(None)

def test_board_contains_all_three_workflow_columns(conn, users, project, task):
    board = BOARD.get_kanban_board(conn, users['leader'], project['id'])
    assert set(board['columns']) == {'TODO', 'DOING', 'DONE'}
    assert len(board['columns']['TODO']) == 1
    assert board['columns']['TODO'][0]['title'] == 'Initial task'

def test_board_filters_tasks_by_title_status_and_priority(conn, users, project):
    TASKS.create_task(conn, users['leader'], project['id'], 'Write API tests', '2026-12-21', users['member']['id'], priority='HIGH', status='DOING')
    TASKS.create_task(conn, users['leader'], project['id'], 'Prepare user guide', '2026-12-22', users['member']['id'], priority='LOW', status='TODO')
    board = BOARD.get_kanban_board(conn, users['leader'], project['id'], search_title='API', status='DOING', priority='HIGH')
    assert [item['title'] for item in board['tasks']] == ['Write API tests']

def test_board_rejects_invalid_status_filter(conn, users, project):
    with pytest.raises(ValueError, match='Invalid status filter'):
        BOARD.get_kanban_board(conn, users['leader'], project['id'], status='BLOCKED')

def test_board_rejects_invalid_sort_order(conn, users, project):
    with pytest.raises(ValueError, match='sort_order'):
        BOARD.get_kanban_board(conn, users['leader'], project['id'], sort_order='SIDEWAYS')

def test_member_sees_only_projects_with_assigned_tasks(conn, users, project, task):
    visible = BOARD.list_visible_projects(conn, users['member'])
    assert [item['id'] for item in visible] == [project['id']]

def test_project_leader_can_list_owned_projects(conn, users, project):
    visible = BOARD.list_visible_projects(conn, users['leader'])
    assert [item['id'] for item in visible] == [project['id']]

def test_board_rejects_invalid_priority_filter(conn, users, project):
    with pytest.raises(ValueError, match='Invalid priority filter'):
        BOARD.get_kanban_board(conn, users['leader'], project['id'], priority='CRITICAL')

def test_create_task_stores_valid_task(conn, users, project):
    created = TASKS.create_task(conn, users['leader'], project['id'], 'Implement tests', '2026-12-25', users['member']['id'], priority='HIGH', status='DOING', description='QA work')
    assert created['title'] == 'Implement tests'
    assert created['status'] == 'DOING'
    assert created['priority'] == 'HIGH'
    assert created['assignee_id'] == users['member']['id']

@pytest.mark.parametrize(('title', 'deadline', 'priority', 'status', 'error'), [('   ', '2026-12-25', 'HIGH', 'TODO', 'Title is required'), ('Valid title', '2026-12-25', 'URGENT', 'TODO', 'Priority must be one of'), ('Valid title', '2026-12-25', 'HIGH', 'BLOCKED', 'Status must be one of'), ('Valid title', '25-12-2026', 'HIGH', 'TODO', 'valid date'), ('Valid title', '2026-02-30', 'HIGH', 'TODO', 'valid date')])
def test_create_task_rejects_invalid_fields(conn, users, project, title, deadline, priority, status, error):
    with pytest.raises(ValueError, match=error):
        TASKS.create_task(conn, users['leader'], project['id'], title, deadline, users['member']['id'], priority=priority, status=status)

def test_create_task_rejects_missing_assignee(conn, users, project):
    with pytest.raises(ValueError, match='Assignee is required'):
        TASKS.create_task(conn, users['leader'], project['id'], 'Task', '2026-12-25', None)

def test_create_task_rejects_unknown_project(conn, users):
    with pytest.raises(ValueError, match='Project .* not found'):
        TASKS.create_task(conn, users['leader'], 9999, 'Task', '2026-12-25', users['member']['id'])

def test_update_task_changes_fields_and_records_status_history(conn, users, task):
    updated = TASKS.update_task(conn, users['leader'], task['id'], title='Updated task', status='DONE')
    assert updated['title'] == 'Updated task'
    assert updated['status'] == 'DONE'
    history = conn.execute('SELECT old_status, new_status FROM task_history WHERE task_id = ?', (task['id'],)).fetchall()
    assert [(row['old_status'], row['new_status']) for row in history] == [('TODO', 'DONE')]

def test_move_task_status_changes_only_status_and_records_history(conn, users, task):
    moved = TASKS.move_task_status(conn, users['leader'], task['id'], 'DOING')
    assert moved['status'] == 'DOING'
    assert moved['title'] == 'Initial task'
    history = conn.execute('SELECT old_status, new_status FROM task_history WHERE task_id = ?', (task['id'],)).fetchone()
    assert (history['old_status'], history['new_status']) == ('TODO', 'DOING')

def test_team_member_cannot_delete_task(conn, users, task):
    with pytest.raises(ValueError, match='Project Leader only'):
        TASKS.delete_task(conn, users['member'], task['id'])

def test_project_leader_can_delete_task(conn, users, task):
    result = TASKS.delete_task(conn, users['leader'], task['id'])
    assert result == {'deleted': True, 'task_id': task['id']}
    assert conn.execute('SELECT 1 FROM tasks WHERE id = ?', (task['id'],)).fetchone() is None

def test_only_project_leader_can_create_project(conn, users):
    with pytest.raises(ValueError, match='Project Leader only'):
        PROJECTS.create_project(conn, users['member'], 'Member Project', 'Not allowed')

def test_project_name_is_required(conn, users):
    with pytest.raises(ValueError, match='Project name is required'):
        PROJECTS.create_project(conn, users['leader'], '   ', 'Description')

def test_leader_can_update_project(conn, users, project):
    updated = PROJECTS.update_project(conn, users['leader'], project['id'], 'Renamed', 'New details')
    assert updated['name'] == 'Renamed'
    assert updated['description'] == 'New details'

def test_team_member_cannot_update_or_delete_project(conn, users, project):
    with pytest.raises(ValueError, match='Project Leader only'):
        PROJECTS.update_project(conn, users['member'], project['id'], 'Changed', '')
    with pytest.raises(ValueError, match='Project Leader only'):
        PROJECTS.delete_project(conn, users['member'], project['id'])

def test_progress_calculates_total_and_completion_percentage(conn, users, project):
    for title, status in [('One', 'DONE'), ('Two', 'DOING'), ('Three', 'TODO')]:
        TASKS.create_task(conn, users['leader'], project['id'], title, '2026-12-25', users['member']['id'], status=status)
    progress = PROJECTS.get_project_progress(conn, users['leader'], project['id'])
    assert progress['total'] == 3
    assert progress['counts'] == {'TODO': 1, 'DOING': 1, 'DONE': 1}
    assert progress['completion_pct'] == pytest.approx(33.3)

def test_empty_project_progress_is_zero(conn, users, project):
    progress = PROJECTS.get_project_progress(conn, users['leader'], project['id'])
    assert progress['total'] == 0
    assert progress['completion_pct'] == 0.0

def test_only_project_leader_can_view_history(conn, users, project, task):
    TASKS.update_task(conn, users['leader'], task['id'], status='DOING')
    history = PROJECTS.get_project_history(conn, users['leader'], project['id'])
    assert len(history) == 1
    with pytest.raises(ValueError, match='Project Leader only'):
        PROJECTS.get_project_history(conn, users['member'], project['id'])

def test_deleting_project_cascades_to_its_tasks_and_history(conn, users, project, task):
    TASKS.update_task(conn, users['leader'], task['id'], status='DONE')
    result = PROJECTS.delete_project(conn, users['leader'], project['id'])
    assert result == {'deleted': True, 'project_id': project['id']}
    assert conn.execute('SELECT 1 FROM tasks WHERE project_id = ?', (project['id'],)).fetchone() is None
    assert conn.execute('SELECT 1 FROM task_history WHERE task_id = ?', (task['id'],)).fetchone() is None
