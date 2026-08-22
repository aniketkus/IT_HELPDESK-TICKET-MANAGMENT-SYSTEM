# IT Helpdesk Ticket Management System

A modern, production-grade IT support ticket management backend built with **FastAPI, SQLAlchemy 2.0, Pydantic v2, SQLite, REST API, and Pytest**.

---

## Key Features

- **Full Ticket Lifecycle**: Create, view, update, patch, and delete support tickets.
- **Workflow State Management**: Track progress across `Open` → `In Progress` → `Resolved` → `Closed` with automatic timestamp tracking (`resolved_at`, `closed_at`) and resolution notes.
- **Support Staff Assignment**: Assign tickets to specialists with tracked assignment history (`PATCH /api/tickets/{id}/assign`).
- **Ticket Comments & Notes**: Collaborate on tickets with a dedicated comments sub-system (`POST /api/tickets/{id}/comments`).
- **Audit & Activity Timeline**: Automatically records ticket creations, field edits, status changes, assignments, and comments.
- **Search, Filter & Pagination**: Filter by status, priority, category, and assignee; search across multiple fields; and paginate results with customizable page sizes and sorting.
- **Interactive Dashboard**: Real-time aggregate statistics for ticket status distribution, priority breakdown, category distribution, unassigned queues, and urgent open tickets.
- **Modern Python Architecture**: Built with Python 3.12+, SQLAlchemy 2.0 `Mapped` declarative syntax, timezone-aware datetime handling, and Pydantic v2 schemas.
- **Interactive Swagger Documentation**: Self-documenting OpenAPI UI available out of the box at `/docs`.
- **Automated Testing Suite**: Comprehensive test coverage using `pytest` and isolated in-memory test databases.

---

## Tech Stack

- **Python**: 3.12+
- **Framework**: FastAPI
- **ORM & Database**: SQLAlchemy 2.0, SQLite
- **Data Validation**: Pydantic v2
- **Server**: Uvicorn
- **Testing**: Pytest, HTTPX

---

## Project Structure

```text
it-helpdesk-ticket-management-system/
├── app/
│   ├── __init__.py
│   ├── database.py       # SQLAlchemy 2.0 engine, DeclarativeBase & Session dependency
│   ├── main.py           # FastAPI application, lifespan manager & REST endpoints
│   ├── models.py         # SQLAlchemy ORM models (Ticket, TicketComment, TicketActivityLog)
│   └── schemas.py        # Pydantic v2 schemas, Enums, and validation models
├── tests/
│   └── test_api.py       # Pytest automated test suite
├── .gitignore
├── requirements.txt      # Project dependencies
├── schema.sql            # SQLite database schema and index definitions
└── README.md             # Project documentation
```

---

## Quickstart & Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/aniketkus/IT_HELPDESK-TICKET-MANAGMENT-SYSTEM.git
cd IT_HELPDESK-TICKET-MANAGMENT-SYSTEM
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the API server

```bash
uvicorn app.main:app --reload
```

The API server will start at `http://127.0.0.1:8000`.

### 5. Interactive API Documentation

Visit **Swagger UI** in your browser:
```text
http://127.0.0.1:8000/docs
```
Or view ReDoc at:
```text
http://127.0.0.1:8000/redoc
```

---

## API Endpoints

| Category | Method | Endpoint | Description |
|---|---|---|---|
| **Health** | `GET` | `/` | Health check & API status |
| **Tickets** | `POST` | `/api/tickets` | Create a new ticket |
| **Tickets** | `GET` | `/api/tickets` | List tickets (with search, filtering, pagination, sorting) |
| **Tickets** | `GET` | `/api/tickets/{id}` | Get ticket details (includes comments and activity logs) |
| **Tickets** | `PUT` | `/api/tickets/{id}` | Update all ticket fields |
| **Tickets** | `PATCH` | `/api/tickets/{id}` | Partially update ticket fields |
| **Tickets** | `DELETE` | `/api/tickets/{id}` | Delete ticket (cascades comments and audit logs) |
| **Workflow** | `PATCH` | `/api/tickets/{id}/status` | Update workflow status (`Open`, `In Progress`, `Resolved`, `Closed`) |
| **Workflow** | `PATCH` | `/api/tickets/{id}/assign` | Assign ticket to support staff |
| **Comments** | `POST` | `/api/tickets/{id}/comments` | Add a comment or note to a ticket |
| **Comments** | `GET` | `/api/tickets/{id}/comments` | List all comments for a ticket |
| **Activity** | `GET` | `/api/tickets/{id}/activity` | Retrieve the activity and audit timeline |
| **Dashboard** | `GET` | `/api/dashboard` | Aggregated ticket metrics and queue statistics |

---

## Example Payloads

### Create Ticket (`POST /api/tickets`)

```json
{
  "title": "VPN connection drops every 10 minutes",
  "description": "Remote employee unable to maintain stable connection through corporate VPN.",
  "priority": "High",
  "status": "Open",
  "requester": "Aniket Sharma",
  "assigned_to": "Network Team",
  "category": "Network"
}
```

### Add Comment (`POST /api/tickets/1/comments`)

```json
{
  "author": "Network Specialist",
  "content": "Identified MTU packet size mismatch on gateway. Deploying patch configuration."
}
```

### Resolve Ticket (`PATCH /api/tickets/1/status`)

```json
{
  "status": "Resolved",
  "resolution_notes": "Updated client VPN profile with corrected MTU settings. Connection verified.",
  "updated_by": "Network Specialist"
}
```

---

## Running Tests

Run the complete test suite:

```bash
pytest -v
```

---

## Database Schema

The database is automatically created on startup via SQLAlchemy, or you can manually initialize SQLite using `schema.sql`:

```bash
sqlite3 helpdesk.db < schema.sql
```

---

## Resume Description

**IT Helpdesk Ticket Management System | Python, FastAPI, SQLAlchemy, SQLite, Pydantic, REST API, Pytest**

- Designed and engineered a production-ready IT helpdesk REST API using FastAPI, SQLAlchemy 2.0, Pydantic v2, and SQLite.
- Implemented full ticket lifecycle management with status workflow progressions (`Open` → `In Progress` → `Resolved` → `Closed`), automatic timestamp auditing, and resolution tracking.
- Developed real-time audit logging and ticket commenting features to maintain chronological collaboration and accountability.
- Built advanced multi-parameter search, dynamic filtering (by priority, status, category, assignee), pagination, and dashboard metrics endpoints.
- Achieved 100% endpoint test coverage using Pytest with automated in-memory SQLite database isolation.

