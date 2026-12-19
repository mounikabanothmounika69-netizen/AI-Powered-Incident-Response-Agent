
from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime

from app.database import Base


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)

    service = Column(String(100), nullable=False)

    description = Column(Text, nullable=False)

    logs = Column(Text, nullable=True)

    environment = Column(String(50), nullable=False)

    category = Column(String(100), nullable=True)

    severity = Column(String(50), nullable=True)

    root_cause = Column(Text, nullable=True)

    recommendation = Column(Text, nullable=True)

    status = Column(String(50), default="Open")

    created_at = Column(DateTime, default=datetime.utcnow)

    feedback = Column(String(50), nullable=True)

    feedback_comments = Column(Text, nullable=True)