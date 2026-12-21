# Project Task & Progress Tracking System (Mini Kanban) — Idea #5

**Course:** Software Engineering (901341) — Al al-Bayt University  
**Team Name:** PyBlaze  
**Repository:** `https://github.com/La1th05/Project-Task-Progress-Tracking-System-Mini-Kanban-`  
**Stage:** Stage 3 — Software Implementation, Frontend Integration & Testing

---

## 1. Purpose & MVP Scope Boundaries
This repository implements the **Stage 3 Minimum Viable Product (MVP)** for the **Mini Kanban Task & Progress Tracking System**, translating our approved Stage 1 Mini-SRS (`FR-1` to `FR-5`, `NFR-1` to `NFR-5`) and Stage 2 designs (`3-Tier Architecture`, `4-Table ER Diagram`, and `UI Mockups`) into an integrated, testable web application:
- **Scope Limit:** **4 normalized relational tables** (`users`, `projects`, `tasks`, `task_history`) and **5 core CRUD workflows** (`FR-1` to `FR-5`), with no out-of-scope expansion prior to Stage 4.
- **Strict 3-Tier Separation:** Presentation (`src/frontend/`) communicates exclusively with the FastAPI HTTP layer (`src/api/api.py`) via `httpx` using `X-Session-Token` headers—with **no direct database access** from the UI tier.

### Five Core CRUD Workflows (`FR-1` to `FR-5`)
1. **Authentication & Roles (`FR-1`):** Account registration, email/password sign-in, and sign-out using PBKDF2-HMAC-SHA256 password hashing, sanitized user responses, server-side session tokens, role-based routing, and Tier-2 access guards (`Project Leader` vs. `Team Member`).
2. **Browse, Search & Filter (`FR-2`):** Interactive three-column Kanban board (`TODO`, `DOING`, `DONE`) with title search, status/priority/assignee filters, and deadline sorting (`ASC`/`DESC`).
3. **Create Task (`FR-3`):** Create tasks via modal dialog linked to an existing project and assignee with required-field, priority (`LOW`, `MEDIUM`, `HIGH`), status, and ISO deadline (`YYYY-MM-DD`) validation.
4. **Update, Move & Delete Task (`FR-4`):** Edit task details via modal and move tasks across columns via drag-and-drop or the editor with atomic `task_history` audit logging; task deletion is restricted server-side to the `Project Leader`.
5. **Project Management & Basic Reports (`FR-5`):** `Project Leader` CRUD for projects (with cascade delete), real-time progress summary (`total`, status counts, completion percentage), and read-only status transition history dashboard.

---

## 2. Team Members & Role Distribution (Team PyBlaze)

| # | Full Name | University ID | Primary Role |
| :-: | :--- | :--- | :--- |
| 1 | Laith Bassam Mahmoud Jaber | `2300908020` | Team Leader — Backend CRUD, Business Logic & Integration |
| 2 | Faris Jehad Rajab Al-Natsheh | `2300908018` | System Architecture (3-Tier) & Database Design (ER) |
| 3 | Mashhour Rami Mashhour Abu Sneneh | `2350908014` | Requirements Analysis & Use Case Modeling (Mini-SRS) |
| 4 | Qusai Riyad Shafiq Abu Khalil | `2350908018` | Frontend UI Mockups & User Flows |
| 5 | Ziad Fadi Ata Al-Buraissi | `2300908093` | Testing, QA & Documentation |

---

## 3. 3-Tier Architecture & Technology Stack

| Tier | Technology | Responsibilities |
| :--- | :--- | :--- |
| **Tier-1 (Presentation)** | Gradio + Jinja2 + HTML5 / CSS3 / Vanilla JS + `httpx` | Login & registration modals, responsive 3-column Kanban board with drag-and-drop, filters, task/project editors, and Leader dashboard; holds session token in server-side `gr.State` and calls Tier-2 over HTTP only |
| **Tier-2 (Business Logic & API)** | Python 3 + FastAPI (`src/api/api.py`) | Input validation, PBKDF2 auth & session store, server-side role guards (`401`/`403` enforcement), filtering/sorting, atomic status transitions, and progress calculation |
| **Tier-3 (Data Layer)** | SQLite3 (`PRAGMA foreign_keys = ON`) | 4 normalized tables (`users`, `projects`, `tasks`, `task_history`), PK/FK cascade rules, `CHECK` constraints, and query indexes |

---

## 4. Repository Structure
```text
Project-Task-Progress-Tracking-System-Mini-Kanban-/
├── README.md
├── .gitignore
├── run.py                              # Unified local launcher (mounts Gradio UI + FastAPI API)
├── DataBase/
│   ├── schema.sql                      # Tier-3: 4-table relational schema, constraints & indexes
│   ├── seed.py                         # Initializes and seeds SQLite DB with hashed passwords
│   └── Task & Progress Tracking System (Mini Kanban).sqlite  # Local SQLite DB (generated on seed)
├── src/
│   ├── __init__.py
│   ├── db/
│   │   ├── __init__.py
│   │   └── connection.py               # SQLite connection helper, schema loader & ACID transactions
│   ├── auth/
│   │   ├── __init__.py
│   │   └── auth_service.py             # FR-1: Registration, login, PBKDF2 hashing & role guards
│   ├── Board/
│   │   ├── __init__.py
│   │   └── board_service.py            # FR-2: Board columns, title search, filters & deadline sort
│   ├── Tasks/
│   │   ├── __init__.py
│   │   └── task_service.py             # FR-3 & FR-4: Task CRUD, atomic history log & Leader delete
│   ├── Projects/
│   │   ├── __init__.py
│   │   └── project_service.py          # FR-5: Leader project CRUD, progress summary & history view
│   ├── api/
│   │   ├── __init__.py
│   │   └── api.py                      # FastAPI HTTP adapter & in-memory session store (/api/*)
│   └── frontend/
│       ├── app.py                      # Gradio + Jinja2 UI shell and state binding
│       ├── controller.py               # UI event-to-API transition controller (no direct DB access)
│       ├── client.py                   # httpx HTTP transport wrapper for /api/* calls
│       ├── actions.js                  # Client-side modals, form validation & Kanban drag-and-drop
│       ├── style.css                   # Responsive desktop/mobile styling
│       └── templates/
│           ├── workspace.html          # Main shell layout, sidebar & topbar
│           ├── login.html              # Sign-in screen, demo quick-fill & register modal
│           ├── board.html              # 3-column Kanban board, progress bar & filters
│           ├── dashboard.html          # Leader progress ring, metrics & status history
│           ├── dialogs.html            # Task, project & delete confirmation modals
│           └── parts.html              # Reusable SVG icon, logo, avatar & badge macros
└── tests/
    ├── testing.py                      # Automated pytest suite covering TC-01 through TC-05
    └── test_results.txt                # Recorded pytest execution log
```

---

## 5. Setup & Running Locally

### Prerequisites
- Python 3.10+
- `pip`

### Installation & Database Seed
```bash
# 1. Clone the repository
git clone [https://github.com/La1th05/Project-Task-Progress-Tracking-System-Mini-Kanban-.git](https://github.com/La1th05/Project-Task-Progress-Tracking-System-Mini-Kanban-.git)
cd Project-Task-Progress-Tracking-System-Mini-Kanban-

# 2. Create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 3. Install dependencies
pip install fastapi uvicorn gradio jinja2 httpx pytest

# 4. Initialize and seed the 4-table SQLite database (optional: run.py auto-seeds if empty)
python -m DataBase.seed
```

### Option A — Run Unified App (Recommended)
Starts both the FastAPI backend and the Gradio frontend on a single local URL (with local demo quick-fill buttons enabled):
```bash
python run.py
```
- **Web Application (UI):** `http://127.0.0.1:7860`
- **Interactive API Docs (Swagger):** `http://127.0.0.1:7860/docs`

### Option B — Run Decoupled API & Frontend (2 Terminals)
Useful during API debugging with auto-reload:
```bash
# Terminal 1 — Seed DB and start FastAPI on port 8000
python -m DataBase.seed
uvicorn src.api.api:app --host 127.0.0.1 --port 8000 --reload
```
```powershell
# Terminal 2 (PowerShell) — Point Gradio frontend to the external API
$env:PYBLAZE_API = "[http://127.0.0.1:8000](http://127.0.0.1:8000)"
python run.py
```
*(Optional environment variables: `PYBLAZE_PORT` defaults to `7860`; set `PYBLAZE_OPEN=1` to auto-open the browser on launch.)*

### Seeded Demo Accounts (Local Development Only)
| Role | Email | Password | Default Route |
| :--- | :--- | :--- | :--- |
| `Project Leader` | `2300908020@st.aabu.edu.jo` | `Leader123!` | Project Dashboard |
| `Team Member` | `2300908018@st.aabu.edu.jo` | `Member123!` | Kanban Board |

*(New accounts can also be created directly from the **Create an account** button on the login screen via `POST /api/auth/register`.)*

---
## 6. Testing & Verification (`TC-01` to `TC-05`)
Run the automated unit test suite from the project root:
```bash
pytest -v
```

| Test ID | Requirement | Verified Scope |
| :--- | :--- | :--- |
| `TC-01` | `FR-1` (Auth & Roles) | Valid registration/login & role routing vs. invalid credentials (`401`) and unauthorized role actions (`403`) |
| `TC-02` | `FR-2` (Browse & Search) | Board grouping, title search, status/priority/assignee filters, and deadline sorting |
| `TC-03` | `FR-3` (Create Task) | Valid task creation vs. empty title, invalid priority/status, or malformed deadline rejection |
| `TC-04` | `FR-4` (Update & Delete) | Task edit, status move with automatic `task_history` insert, and Leader-only deletion |
| `TC-05` | `FR-5` (Projects & Reports) | Leader project CRUD, cascade deletion, completion progress calculation, and Leader-only history |
