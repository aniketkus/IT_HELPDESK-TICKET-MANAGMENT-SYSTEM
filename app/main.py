import math
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import Ticket, TicketActivityLog, TicketComment
from .schemas import (
    PRIORITIES,
    STATUSES,
    ActivityLogResponse,
    CommentCreate,
    CommentResponse,
    DashboardStatsResponse,
    PaginatedTicketsResponse,
    TicketAssignUpdate,
    TicketCreate,
    TicketDetailResponse,
    TicketPriority,
    TicketResponse,
    TicketStatus,
    TicketStatusUpdate,
    TicketUpdate,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="IT Helpdesk Ticket Management System",
    description="REST API for creating, prioritizing, tracking, and resolving IT support tickets with comments and activity timeline.",
    version="2.0.0",
    lifespan=lifespan,
)

frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")


def log_activity(
    db: Session,
    ticket_id: int,
    action: str,
    performed_by: str = "System",
    field_name: Optional[str] = None,
    old_value: Optional[str] = None,
    new_value: Optional[str] = None,
) -> TicketActivityLog:
    entry = TicketActivityLog(
        ticket_id=ticket_id,
        action=action,
        field_name=field_name,
        old_value=str(old_value) if old_value is not None else None,
        new_value=str(new_value) if new_value is not None else None,
        performed_by=performed_by,
        created_at=datetime.now(timezone.utc),
    )
    db.add(entry)
    return entry


def validate_ticket_values(priority: Optional[str] = None, ticket_status: Optional[str] = None):
    if priority is not None and priority not in PRIORITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid priority. Use one of: {', '.join(sorted(PRIORITIES))}",
        )
    if ticket_status is not None and ticket_status not in STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Use one of: {', '.join(sorted(STATUSES))}",
        )


@app.get("/", tags=["Frontend & Health"])
def root():
    index_file = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {
        "project": "IT Helpdesk Ticket Management System",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Frontend & Health"])
def health():
    return {
        "project": "IT Helpdesk Ticket Management System",
        "version": "2.0.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return status.HTTP_204_NO_CONTENT




@app.post(
    "/api/tickets",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tickets"],
)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)):
    validate_ticket_values(payload.priority.value, payload.status.value)

    ticket_data = payload.model_dump()
    ticket_data["priority"] = payload.priority.value
    ticket_data["status"] = payload.status.value
    ticket = Ticket(**ticket_data)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    log_activity(
        db=db,
        ticket_id=ticket.id,
        action="created",
        performed_by=ticket.requester,
        new_value=f"Ticket '{ticket.title}' created with priority {ticket.priority}",
    )
    db.commit()

    return ticket


@app.get("/api/tickets", response_model=PaginatedTicketsResponse, tags=["Tickets"])
def list_tickets(
    db: Session = Depends(get_db),
    ticket_status: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = None,
    category: Optional[str] = None,
    assigned_to: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(default=1, ge=1, description="Page number"),
    page_size: int = Query(default=10, ge=1, le=100, description="Items per page"),
    sort_by: str = Query(default="created_at", description="Field to sort by: created_at, updated_at, priority, status"),
    order: str = Query(default="desc", pattern="^(asc|desc)$", description="Sort order: asc or desc"),
):
    validate_ticket_values(priority=priority, ticket_status=ticket_status)

    query = db.query(Ticket)

    if ticket_status:
        query = query.filter(Ticket.status == ticket_status)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if category:
        query = query.filter(Ticket.category.ilike(f"%{category}%"))
    if assigned_to:
        query = query.filter(Ticket.assigned_to.ilike(f"%{assigned_to}%"))
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Ticket.title.ilike(pattern),
                Ticket.description.ilike(pattern),
                Ticket.requester.ilike(pattern),
                Ticket.category.ilike(pattern),
                Ticket.assigned_to.ilike(pattern),
            )
        )

    total = query.count()

    sort_column = getattr(Ticket, sort_by, Ticket.created_at)
    if order == "desc":
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())

    offset = (page - 1) * page_size
    items = query.offset(offset).limit(page_size).all()
    total_pages = math.ceil(total / page_size) if total > 0 else 1

    return PaginatedTicketsResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@app.get("/api/tickets/{ticket_id}", response_model=TicketDetailResponse, tags=["Tickets"])
def get_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")
    return ticket


@app.put("/api/tickets/{ticket_id}", response_model=TicketResponse, tags=["Tickets"])
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    p_val = payload.priority.value if payload.priority else None
    s_val = payload.status.value if payload.status else None
    validate_ticket_values(priority=p_val, ticket_status=s_val)

    updates = payload.model_dump(exclude_unset=True)
    for field, new_val in updates.items():
        if isinstance(new_val, Enum):
            new_val = new_val.value
        old_val = getattr(ticket, field)
        if old_val != new_val:
            log_activity(
                db=db,
                ticket_id=ticket.id,
                action="updated",
                performed_by="Staff",
                field_name=field,
                old_value=str(old_val),
                new_value=str(new_val),
            )
            setattr(ticket, field, new_val)

    ticket.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(ticket)
    return ticket


@app.patch("/api/tickets/{ticket_id}", response_model=TicketResponse, tags=["Tickets"])
def partial_update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    db: Session = Depends(get_db),
):
    return update_ticket(ticket_id=ticket_id, payload=payload, db=db)


@app.delete("/api/tickets/{ticket_id}", tags=["Tickets"])
def delete_ticket(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    db.delete(ticket)
    db.commit()
    return {"message": "Ticket deleted successfully", "ticket_id": ticket_id}


@app.patch(
    "/api/tickets/{ticket_id}/status",
    response_model=TicketResponse,
    tags=["Workflow"],
)
def update_ticket_status(
    ticket_id: int,
    payload: Optional[TicketStatusUpdate] = None,
    ticket_status: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    target_status = payload.status.value if payload else ticket_status
    if not target_status:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be provided in body or query param",
        )

    validate_ticket_values(ticket_status=target_status)

    old_status = ticket.status
    ticket.status = target_status
    performed_by = payload.updated_by if payload else "Staff"

    now = datetime.now(timezone.utc)
    if target_status == TicketStatus.RESOLVED.value:
        ticket.resolved_at = now
    elif target_status == TicketStatus.CLOSED.value:
        ticket.closed_at = now
        if not ticket.resolved_at:
            ticket.resolved_at = now

    if payload and payload.resolution_notes:
        ticket.resolution_notes = payload.resolution_notes

    ticket.updated_at = now

    log_activity(
        db=db,
        ticket_id=ticket.id,
        action="status_updated",
        performed_by=performed_by,
        field_name="status",
        old_value=old_status,
        new_value=target_status,
    )

    db.commit()
    db.refresh(ticket)
    return ticket


@app.patch(
    "/api/tickets/{ticket_id}/assign",
    response_model=TicketResponse,
    tags=["Workflow"],
)
def assign_ticket(
    ticket_id: int,
    payload: TicketAssignUpdate,
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    old_assignee = ticket.assigned_to
    ticket.assigned_to = payload.assigned_to
    ticket.updated_at = datetime.now(timezone.utc)

    log_activity(
        db=db,
        ticket_id=ticket.id,
        action="assigned",
        performed_by=payload.assigned_by,
        field_name="assigned_to",
        old_value=old_assignee,
        new_value=payload.assigned_to,
    )

    db.commit()
    db.refresh(ticket)
    return ticket


@app.post(
    "/api/tickets/{ticket_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Comments"],
)
def add_ticket_comment(
    ticket_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    comment = TicketComment(
        ticket_id=ticket_id,
        author=payload.author,
        content=payload.content,
        created_at=datetime.now(timezone.utc),
    )
    db.add(comment)

    log_activity(
        db=db,
        ticket_id=ticket_id,
        action="comment_added",
        performed_by=payload.author,
        new_value=payload.content[:100],
    )

    db.commit()
    db.refresh(comment)
    return comment


@app.get(
    "/api/tickets/{ticket_id}/comments",
    response_model=List[CommentResponse],
    tags=["Comments"],
)
def get_ticket_comments(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    return (
        db.query(TicketComment)
        .filter(TicketComment.ticket_id == ticket_id)
        .order_by(TicketComment.created_at.asc())
        .all()
    )


@app.get(
    "/api/tickets/{ticket_id}/activity",
    response_model=List[ActivityLogResponse],
    tags=["Activity"],
)
def get_ticket_activity(ticket_id: int, db: Session = Depends(get_db)):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    return (
        db.query(TicketActivityLog)
        .filter(TicketActivityLog.ticket_id == ticket_id)
        .order_by(TicketActivityLog.created_at.desc())
        .all()
    )


@app.get("/api/dashboard", response_model=DashboardStatsResponse, tags=["Dashboard"])
def dashboard(db: Session = Depends(get_db)):
    total = db.query(Ticket).count()

    # Status counts
    by_status = {}
    for st in sorted(STATUSES):
        by_status[st] = db.query(Ticket).filter(Ticket.status == st).count()

    # Priority counts
    by_priority = {}
    for pr in sorted(PRIORITIES):
        by_priority[pr] = db.query(Ticket).filter(Ticket.priority == pr).count()

    # Category counts
    category_counts = (
        db.query(Ticket.category, func.count(Ticket.id))
        .group_by(Ticket.category)
        .all()
    )
    by_category = {cat: count for cat, count in category_counts if cat}

    high_priority_open = (
        db.query(Ticket)
        .filter(
            Ticket.priority.in_(["High", "Critical"]),
            Ticket.status.in_(["Open", "In Progress"]),
        )
        .count()
    )

    unassigned_tickets = (
        db.query(Ticket)
        .filter(
            or_(Ticket.assigned_to == None, Ticket.assigned_to == ""),  # noqa: E711
            Ticket.status.in_(["Open", "In Progress"]),
        )
        .count()
    )

    resolved_tickets = (
        db.query(Ticket)
        .filter(Ticket.status.in_(["Resolved", "Closed"]))
        .count()
    )

    return DashboardStatsResponse(
        total_tickets=total,
        by_status=by_status,
        by_priority=by_priority,
        by_category=by_category,
        high_priority_open=high_priority_open,
        unassigned_tickets=unassigned_tickets,
        resolved_tickets=resolved_tickets,
    )

