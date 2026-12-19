
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Incident
from app.schemas import FeedbackCreate

router = APIRouter(
    prefix="/incidents",
    tags=["Feedback"]
)


@router.post("/{incident_id}/feedback")
def submit_feedback(
    incident_id: int,
    feedback_data: FeedbackCreate,
    db: Session = Depends(get_db)
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if not incident:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    if feedback_data.feedback not in [
        "Resolved", "Not resolved", "Partially resolved"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Invalid feedback"
        )

    incident.status = feedback_data.feedback
    incident.feedback = feedback_data.feedback
    incident.feedback_comments = feedback_data.comments

    db.commit()

    return {
        "message": "Feedback submitted successfully",
        "incident_id": incident_id,
        "feedback": feedback_data.feedback
    }
