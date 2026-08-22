import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.schemas import TicketPriority, TicketStatus

# Use an in-memory SQLite database for test isolation
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def test_root():
    response = client.get("/")
    assert response.status_code == 200


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "running"
    assert data["version"] == "2.0.0"


def test_create_and_get_ticket():
    payload = {
        "title": "VPN access issue",
        "description": "Unable to connect to company VPN from home.",
        "priority": "High",
        "status": "Open",
        "requester": "Alice Johnson",
        "assigned_to": "IT Support",
        "category": "Network",
    }

    response = client.post("/api/tickets", json=payload)
    assert response.status_code == 201
    created = response.json()
    ticket_id = created["id"]
    assert created["title"] == payload["title"]
    assert created["priority"] == "High"
    assert created["status"] == "Open"
    assert created["requester"] == "Alice Johnson"

    # Fetch detailed ticket view
    get_response = client.get(f"/api/tickets/{ticket_id}")
    assert get_response.status_code == 200
    ticket_detail = get_response.json()
    assert ticket_detail["id"] == ticket_id
    assert len(ticket_detail["activity_logs"]) >= 1
    assert ticket_detail["activity_logs"][0]["action"] == "created"


def test_invalid_ticket_creation():
    # Invalid priority
    payload = {
        "title": "Test Issue",
        "description": "Test description here",
        "priority": "SuperUrgent",
        "status": "Open",
        "requester": "Bob",
    }
    response = client.post("/api/tickets", json=payload)
    assert response.status_code == 422

    # Title too short
    payload_short = {
        "title": "AB",
        "description": "Valid description",
        "priority": "Low",
        "status": "Open",
        "requester": "Bob",
    }
    response_short = client.post("/api/tickets", json=payload_short)
    assert response_short.status_code == 422


def test_list_tickets_with_filters_and_pagination():
    # Seed 3 tickets
    tickets_data = [
        {"title": "Printer jammed in HR", "description": "HR printer offline", "priority": "Low", "status": "Open", "requester": "Carol", "category": "Hardware", "assigned_to": "John"},
        {"title": "Email server down", "description": "Cannot send or receive emails", "priority": "Critical", "status": "In Progress", "requester": "Dave", "category": "Server", "assigned_to": "Sarah"},
        {"title": "Password reset needed", "description": "Locked out of account", "priority": "Medium", "status": "Resolved", "requester": "Eve", "category": "Access", "assigned_to": "John"},
    ]

    for t in tickets_data:
        res = client.post("/api/tickets", json=t)
        assert res.status_code == 201

    # List all
    res = client.get("/api/tickets")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 3
    assert len(data["items"]) == 3
    assert data["page"] == 1
    assert data["total_pages"] == 1

    # Filter by status
    res_status = client.get("/api/tickets?status=Open")
    assert res_status.status_code == 200
    assert res_status.json()["total"] == 1
    assert res_status.json()["items"][0]["title"] == "Printer jammed in HR"

    # Filter by priority
    res_pri = client.get("/api/tickets?priority=Critical")
    assert res_pri.status_code == 200
    assert res_pri.json()["total"] == 1
    assert res_pri.json()["items"][0]["title"] == "Email server down"

    # Search filter
    res_search = client.get("/api/tickets?search=Password")
    assert res_search.status_code == 200
    assert res_search.json()["total"] == 1
    assert res_search.json()["items"][0]["title"] == "Password reset needed"

    # Pagination test: page_size=2
    res_page = client.get("/api/tickets?page=1&page_size=2")
    assert res_page.status_code == 200
    page_data = res_page.json()
    assert len(page_data["items"]) == 2
    assert page_data["total"] == 3
    assert page_data["total_pages"] == 2


def test_update_ticket():
    res = client.post(
        "/api/tickets",
        json={
            "title": "Software installation",
            "description": "Need IDE installed",
            "priority": "Low",
            "status": "Open",
            "requester": "Frank",
            "category": "Software",
        },
    )
    assert res.status_code == 201
    ticket_id = res.json()["id"]

    # Full update
    update_res = client.put(
        f"/api/tickets/{ticket_id}",
        json={
            "title": "Software installation - Approved",
            "description": "Need IDE installed and configured",
            "priority": "High",
            "status": "In Progress",
        },
    )
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["title"] == "Software installation - Approved"
    assert updated["priority"] == "High"
    assert updated["status"] == "In Progress"

    # Verify activity logs recorded changes
    act_res = client.get(f"/api/tickets/{ticket_id}/activity")
    assert act_res.status_code == 200
    activities = act_res.json()
    assert len(activities) >= 2


def test_workflow_status_and_timestamps():
    res = client.post(
        "/api/tickets",
        json={
            "title": "Network outage in Bldg B",
            "description": "Switch offline",
            "priority": "Critical",
            "status": "Open",
            "requester": "Grace",
        },
    )
    ticket_id = res.json()["id"]

    # Transition to Resolved
    patch_res = client.patch(
        f"/api/tickets/{ticket_id}/status",
        json={"status": "Resolved", "resolution_notes": "Replaced faulty switch PSU", "updated_by": "Senior NetEng"},
    )
    assert patch_res.status_code == 200
    resolved = patch_res.json()
    assert resolved["status"] == "Resolved"
    assert resolved["resolution_notes"] == "Replaced faulty switch PSU"
    assert resolved["resolved_at"] is not None

    # Transition to Closed
    close_res = client.patch(
        f"/api/tickets/{ticket_id}/status",
        json={"status": "Closed", "updated_by": "Helpdesk Lead"},
    )
    assert close_res.status_code == 200
    closed = close_res.json()
    assert closed["status"] == "Closed"
    assert closed["closed_at"] is not None


def test_assign_ticket():
    res = client.post(
        "/api/tickets",
        json={
            "title": "Monitor flickering",
            "description": "DisplayPort cable loose or monitor bad",
            "priority": "Medium",
            "status": "Open",
            "requester": "Henry",
        },
    )
    ticket_id = res.json()["id"]

    # Assign
    assign_res = client.patch(
        f"/api/tickets/{ticket_id}/assign",
        json={"assigned_to": "Hardware Specialist", "assigned_by": "IT Dispatch"},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["assigned_to"] == "Hardware Specialist"

    # Activity log
    act_res = client.get(f"/api/tickets/{ticket_id}/activity")
    assert act_res.status_code == 200
    assign_log = [a for a in act_res.json() if a["action"] == "assigned"]
    assert len(assign_log) == 1
    assert assign_log[0]["performed_by"] == "IT Dispatch"


def test_ticket_comments():
    res = client.post(
        "/api/tickets",
        json={
            "title": "Access to Cloud Console",
            "description": "Need developer role in GCP",
            "priority": "Medium",
            "status": "Open",
            "requester": "Ivy",
        },
    )
    ticket_id = res.json()["id"]

    # Add comment 1
    c1_res = client.post(
        f"/api/tickets/{ticket_id}/comments",
        json={"author": "Cloud Admin", "content": "Checking manager approval."},
    )
    assert c1_res.status_code == 201
    assert c1_res.json()["author"] == "Cloud Admin"

    # Add comment 2
    c2_res = client.post(
        f"/api/tickets/{ticket_id}/comments",
        json={"author": "Ivy", "content": "Manager approval is attached in ticket request."},
    )
    assert c2_res.status_code == 201

    # List comments
    comments_res = client.get(f"/api/tickets/{ticket_id}/comments")
    assert comments_res.status_code == 200
    comments = comments_res.json()
    assert len(comments) == 2
    assert comments[0]["content"] == "Checking manager approval."


def test_delete_ticket():
    res = client.post(
        "/api/tickets",
        json={
            "title": "Duplicate ticket",
            "description": "Opened by mistake",
            "priority": "Low",
            "status": "Open",
            "requester": "Jack",
        },
    )
    ticket_id = res.json()["id"]

    # Add comment to test cascade
    client.post(
        f"/api/tickets/{ticket_id}/comments",
        json={"author": "Jack", "content": "Please delete."},
    )

    # Delete
    del_res = client.delete(f"/api/tickets/{ticket_id}")
    assert del_res.status_code == 200
    assert del_res.json()["ticket_id"] == ticket_id

    # Verify not found
    get_res = client.get(f"/api/tickets/{ticket_id}")
    assert get_res.status_code == 404


def test_dashboard_metrics():
    # Create diverse tickets
    client.post(
        "/api/tickets",
        json={
            "title": "Critical DB Alert",
            "description": "High memory",
            "priority": "Critical",
            "status": "Open",
            "requester": "Admin",
            "category": "Database",
        },
    )
    client.post(
        "/api/tickets",
        json={
            "title": "High Security Patch",
            "description": "CVE patch needed",
            "priority": "High",
            "status": "In Progress",
            "requester": "SecOps",
            "category": "Security",
            "assigned_to": "PatchAdmin",
        },
    )
    client.post(
        "/api/tickets",
        json={
            "title": "Keyboard request",
            "description": "Ergonomic keyboard",
            "priority": "Low",
            "status": "Resolved",
            "requester": "Desk User",
            "category": "Hardware",
            "assigned_to": "IT Support",
        },
    )

    dash_res = client.get("/api/dashboard")
    assert dash_res.status_code == 200
    stats = dash_res.json()

    assert stats["total_tickets"] == 3
    assert stats["by_status"]["Open"] == 1
    assert stats["by_status"]["In Progress"] == 1
    assert stats["by_status"]["Resolved"] == 1
    assert stats["by_priority"]["Critical"] == 1
    assert stats["by_priority"]["High"] == 1
    assert stats["by_priority"]["Low"] == 1
    assert stats["high_priority_open"] == 2
    assert stats["unassigned_tickets"] == 1
    assert stats["resolved_tickets"] == 1

