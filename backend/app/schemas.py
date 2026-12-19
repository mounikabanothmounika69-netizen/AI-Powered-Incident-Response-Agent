
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# Data received when submitting an incident
class IncidentCreate(BaseModel):
    service: str
    description: str
    logs: Optional[str] = None
    environment: str


# Data returned to the frontend
class IncidentResponse(BaseModel):
    id: int
    service: str
    description: str
    logs: Optional[str] = None
    environment: str
    category: Optional[str] = None
    severity: Optional[str] = None
    root_cause: Optional[str] = None
    recommendation: Optional[List[str]] = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


# Data received for resolution feedback
class FeedbackCreate(BaseModel):
    feedback: str
    comments: Optional[str] = None
