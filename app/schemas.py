from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class TicketPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class TicketStatus(str, Enum):
    OPEN = "Open"
    IN_PROGRESS = "In Progress"
    RESOLVED = "Resolved"
    CLOSED = "Closed"


PRIORITIES = {p.value for p in TicketPriority}
STATUSES = {s.value for s in TicketStatus}


class TicketBase(BaseModel):
    title: str = Field(..., min_length=3, max_length=150, description="Brief summary of the issue")
    description: str = Field(..., min_length=5, description="Detailed explanation of the issue")
    priority: TicketPriority = Field(default=TicketPriority.MEDIUM, description="Priority level")
    status: TicketStatus = Field(default=TicketStatus.OPEN, description="Workflow status")
    requester: str = Field(..., min_length=2, max_length=100, description="Person requesting support")
    assigned_to: Optional[str] = Field(default=None, max_length=100, description="Staff assigned to ticket")
    category: str = Field(default="General", min_length=2, max_length=50, description="Category of issue")
    resolution_notes: Optional[str] = Field(default=None, description="Notes on resolution")


class TicketCreate(TicketBase):
    pass


class TicketUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=150)
    description: Optional[str] = Field(default=None, min_length=5)
    priority: Optional[TicketPriority] = None
    status: Optional[TicketStatus] = None
    requester: Optional[str] = Field(default=None, min_length=2, max_length=100)
    assigned_to: Optional[str] = Field(default=None, max_length=100)
    category: Optional[str] = Field(default=None, min_length=2, max_length=50)
    resolution_notes: Optional[str] = None


class TicketStatusUpdate(BaseModel):
    status: TicketStatus = Field(..., description="Target status")
    resolution_notes: Optional[str] = Field(default=None, description="Resolution notes if closing or resolving")
    updated_by: str = Field(default="Staff", min_length=1, max_length=100, description="Name/role updating status")


class TicketAssignUpdate(BaseModel):
    assigned_to: Optional[str] = Field(default=None, max_length=100, description="Assignee name or None to unassign")
    assigned_by: str = Field(default="Manager", min_length=1, max_length=100, description="Person assigning ticket")


class CommentCreate(BaseModel):
    author: str = Field(..., min_length=2, max_length=100, description="Author of the comment")
    content: str = Field(..., min_length=1, max_length=2000, description="Comment text")


class CommentResponse(BaseModel):
    id: int
    ticket_id: int
    author: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ActivityLogResponse(BaseModel):
    id: int
    ticket_id: int
    action: str
    field_name: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    performed_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TicketResponse(TicketBase):
    id: int
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TicketDetailResponse(TicketResponse):
    comments: List[CommentResponse] = []
    activity_logs: List[ActivityLogResponse] = []


class PaginatedTicketsResponse(BaseModel):
    items: List[TicketResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DashboardStatsResponse(BaseModel):
    total_tickets: int
    by_status: dict[str, int]
    by_priority: dict[str, int]
    by_category: dict[str, int]
    high_priority_open: int
    unassigned_tickets: int
    resolved_tickets: int

