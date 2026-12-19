
import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident
from app.schemas import IncidentCreate, IncidentResponse

router = APIRouter(
    prefix="/incidents",
    tags=["Incidents"]
)


# Convert database incident into API response
def format_incident(incident):
    recommendations = []

    if incident.recommendation:
        recommendations = json.loads(incident.recommendation)

    return IncidentResponse(
        id=incident.id,
        service=incident.service,
        description=incident.description,
        logs=incident.logs,
        environment=incident.environment,
        category=incident.category,
        severity=incident.severity,
        root_cause=incident.root_cause,
        recommendation=recommendations,
        status=incident.status,
        created_at=incident.created_at
    )


# 1. Submit a new incident
@router.post("/", response_model=IncidentResponse)
def create_incident(
    incident_data: IncidentCreate,
    db: Session = Depends(get_db)
):
    new_incident = Incident(
        service=incident_data.service,
        description=incident_data.description,
        logs=incident_data.logs,
        environment=incident_data.environment,
        recommendation=json.dumps([]),
        status="Open"
    )

    db.add(new_incident)
    db.commit()
    db.refresh(new_incident)

    return format_incident(new_incident)


# 2. Get all incidents
@router.get("/", response_model=list[IncidentResponse])
def get_incidents(db: Session = Depends(get_db)):
    incidents = db.query(Incident).order_by(
        Incident.created_at.desc()
    ).all()

    return [format_incident(item) for item in incidents]


# 3. Get one incident using its ID
@router.get("/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if incident is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return format_incident(incident)
