# Project Task & Progress Tracking System (Mini Kanban) — Idea #5

**Course:** Software Engineering (901341) — Al al-Bayt University  
**College & Department:** Prince Al Hussein bin Abdullah College for IT — Computer Science Department  
**Semester & Section:** First Semester 2026–2027 | Section S2  
**Team Name:** PyBlaze  
**Repository:** `https://github.com/La1th05/Project-Task-Progress-Tracking-System-Mini-Kanban-`  
**Instructor Account:** `dromali123-lang` (`https://github.com/dromali123-lang`)  
**Stage:** Stage 3 — Software Implementation and Testing (Week 3 | Weight: 7%)

---

## 1. Purpose & MVP Scope Boundaries
This repository implements the **Stage 3 Minimum Viable Product (MVP)** for the **Mini Kanban Task & Progress Tracking System**, translating our approved Stage 1 Mini-SRS (`FR-1` to `FR-5`, `NFR-1` to `NFR-5`) and Stage 2 designs (`3-Tier Architecture`, `4-Table ER Diagram`, and `UI Mockups`) into modular, testable source code:
- **Scope Limit:** **4 normalized relational tables** (`users`, `projects`, `tasks`, `task_history`) and **5 core CRUD workflows** (`FR-1` to `FR-5`), with no out-of-scope expansion prior to Stage 4.
- **3-Tier Separation:** Clean separation between Presentation (Tier-1), Business Logic & Role Guards (Tier-2), and Relational Database Access (Tier-3).
- **Explicitly Excluded from MVP:** Email/SMS notifications, file attachments, external tool integrations, payment/subscriptions, and advanced analytics.

### Five Core CRUD Workflows (`FR-1` to `FR-5`)
1. **Authentication & Roles (`FR-1`):** Email/password sign-in using PBKDF2-HMAC-SHA256 hashing, sanitized user responses, role-based routing, and Tier-2 access guards (`Project Leader` vs. `Team Member`).
2. **Browse, Search & Filter (`FR-2`):** Three-column Kanban board (`TODO`, `DOING`, `DONE`) with title search, status/priority/assignee filtering, and deadline sorting.
3. **Create Task (`FR-3`):** Create tasks linked to an existing project and assignee with required-field, priority (`LOW`, `MEDIUM`, `HIGH`), status, and ISO deadline (`YYYY-MM-DD`) validation.
4. **Update, Move & Delete Task (`FR-4`):** Edit task details and move tasks across workflow columns with atomic `task_history` audit logging; task deletion is restricted server-side to the `Project Leader`.
5. **Project Management & Basic Reports (`FR-5`):** `Project Leader` CRUD for projects (with cascade delete), basic progress summary (`total`, status counts, completion percentage), and read-only status transition history.

---

## 2. Team Members & Role Distribution (Team PyBlaze)

| # | Full Name | University ID | Primary Role |
| :-: | :--- | :--- | :--- |
| 1 | Laith Bassam Mahmoud Jaber | `2300908020` | Team Leader — Backend CRUD & Business Logic |
| 2 | Fares Jihad Rajab Al-Natsheh | `2300908018` | System Architecture (3-Tier) & Database Design (ER) |
| 3 | Mashhour Rami Mashhour Abu Sneneh | `2350908014` | Requirements Analysis & Use Case Modeling (Mini-SRS) |
| 4 | Qusai Riyad Shafiq Abu Khalil | `2350908018` | Frontend UI Mockups & User Flows |
| 5 | Ziad Fadi Ata Al-Buraissi | `2300908093` | Testing, QA & Documentation |

---

## 3. 3-Tier Architecture & Technology Stack

| Tier | Technology | Responsibilities |
| :--- | :--- | :--- |
| **Tier-1 (Presentation)** | HTML5 / CSS3 / JavaScript (UI-1 to UI-5) | Login screen, 3-column Kanban board, task create/edit modals, and leader project dashboard |
| **Tier-2 (Business Logic)** | Python 3 + FastAPI adapter | Input validation, PBKDF2 auth, server-side role guards (`403` enforcement), filtering/sorting, atomic status transitions, and progress calculation |
| **Tier-3 (Data Layer)** | SQLite3 (`PRAGMA foreign_keys = ON`) | 4 normalized tables (`users`, `projects`, `tasks`, `task_history`), PK/FK cascade rules, `CHECK` constraints, and query indexes |

---

## 4. Repository Structure
```text
Project-Task-Progress-Tracking-System-Mini-Kanban-/
├── README.md
├── .gitignore
├── database/
│   ├── schema.sql                  # Tier-3: 4-table relational schema, constraints & indexes
│   └── seed.py                     # Initializes and seeds SQLite DB with hashed passwords
├── src/
│   ├── __init__.py
│   ├── exceptions.py               # Domain errors (Validation, Auth, PermissionDenied, NotFound)
│   ├── db/
│   │   ├── __init__.py
│   │   └── connection.py           # SQLite connection helper, schema loader & ACID transactions
│   ├── auth/
│   │   ├── __init__.py
│   │   └── auth_service.py         # FR-1: Login, PBKDF2 password hashing & role guards
│   ├── board/
│   │   ├── __init__.py
│   │   └── board_service.py        # FR-2: Board columns, title search, filters & deadline sort
│   ├── tasks/
│   │   ├── __init__.py
│   │   └── task_service.py         # FR-3 & FR-4: Task CRUD, atomic history log & Leader delete
│   ├── projects/
│   │   ├── __init__.py
│   │   └── project_service.py      # FR-5: Leader project CRUD, progress summary & history view
│   └── api/
│       ├── __init__.py
│       └── app.py                  # Thin FastAPI HTTP adapter for Tier-1 frontend integration
└── tests/
    └── test_mvp.py                 # Unit tests covering TC-01 through TC-05+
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
pip install fastapi uvicorn pytest

# 4. Initialize and seed the 4-table SQLite database
python -m database.seed
```

### Start the Backend API
```bash
uvicorn src.api.app:app --reload
```
Interactive API documentation will be available at `http://127.0.0.1:8000/docs`.

### Seeded Demo Accounts (Local Development Only)
| Role | Email | Password | Default Route |
| :--- | :--- | :--- | :--- |
| `Project Leader` | `2300908020@st.aabu.edu.jo` | `Leader123!` | Project Dashboard (`UI-5`) |
| `Team Member` | `2300908018@st.aabu.edu.jo` | `Member123!` | Kanban Board (`UI-2`) |

---

## 6. Testing & Verification (`TC-01` to `TC-05`)
Run the automated unit test suite from the project root:
```bash
pytest -v
```

| Test ID | Requirement | Verified Scope |
| :--- | :--- | :--- |
| `TC-01` | `FR-1` (Auth & Roles) | Valid login & role routing vs. invalid credentials (`401`) and unauthorized role actions (`403`) |
| `TC-02` | `FR-2` (Browse & Search) | Board grouping, title search, status/priority/assignee filters, and deadline sorting |
| `TC-03` | `FR-3` (Create Task) | Valid task creation vs. empty title, invalid priority/status, or malformed deadline rejection |
| `TC-04` | `FR-4` (Update & Delete) | Task edit, status move with automatic `task_history` insert, and Leader-only deletion |
| `TC-05` | `FR-5` (Projects & Reports) | Leader project CRUD, cascade deletion, completion progress calculation, and Leader-only history |

---

## 7. Stage 3 Repository & Submission Checklist
- [x] Strict 3-Tier separation across `database/`, `src/`, and `tests/`.
- [x] Core CRUD implemented for `FR-1` through `FR-5` across the 4 approved relational tables.
- [ ] Unit tests (`TC-01` to `TC-05+`) executed with screenshots/logs attached to the Stage 3 PDF report.
- [ ] Repository set to **Public** (or `dromali123-lang` added under `Settings > Collaborators > Add people`).
- [ ] Direct GitHub link and completed Stage 3 PDF uploaded and finalized on Moodle.