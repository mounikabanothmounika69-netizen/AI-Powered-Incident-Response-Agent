
from fastapi import FastAPI

from app.database import engine, Base
from app import models
from app.routes import incidents, feedback

# Create database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI
app = FastAPI(
    title="AI-Powered Incident Response Agent",
    description="Backend API for incident management",
    version="1.0.0"
)

# Register API routes
app.include_router(incidents.router)
app.include_router(feedback.router)


@app.get("/")
def home():
    return {
        "message": "AI Incident Response Backend is running!"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }
