from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from sqlalchemy import Column, String, Integer, Text, JSON, DateTime
from ..database import Base
from datetime import datetime

# Pydantic Models
class LeadIn(BaseModel):
    lead_id: Optional[str] = None
    email: str
    name: Optional[str] = "Unknown"
    company: Optional[str] = None
    subject: Optional[str] = None
    message: Optional[str] = None
    timestamp: Optional[str] = None
    source: Optional[str] = "email"

class LeadOut(BaseModel):
    lead_id: str
    score: int
    summary: str
    company: Optional[Dict[str, Any]] = None
    recommended_action: str
    # Include original data if needed
    name: Optional[str] = None
    email: Optional[str] = None
    timestamp: Optional[str] = None
    message: Optional[str] = None

# SQLAlchemy Model
class Lead(Base):
    __tablename__ = "leads"

    lead_id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    email = Column(String, index=True)
    company_name = Column(String, nullable=True)
    subject = Column(String, nullable=True)
    message = Column(Text, nullable=True)
    timestamp = Column(String, nullable=True) # or DateTime
    source = Column(String, default="email")

    # Analysis results
    score = Column(Integer, default=0)
    summary = Column(Text, nullable=True)
    recommended_action = Column(String, nullable=True)
    company_data = Column(JSON, nullable=True) # Enriched data

    # Classification details
    intent_score = Column(Integer, nullable=True)
    budget_score = Column(Integer, nullable=True)
    urgency_score = Column(Integer, nullable=True)
    fit_score = Column(Integer, nullable=True)
    category = Column(String, nullable=True)
    risks = Column(JSON, nullable=True)

    status = Column(String, default="new") # new, contacted, won, etc.
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "lead_id": self.lead_id,
            "name": self.name,
            "email": self.email,
            "company": self.company_data, # Return enriched data as 'company'
            "score": self.score,
            "summary": self.summary,
            "recommended_action": self.recommended_action,
            "timestamp": self.timestamp,
            "message": self.message,
            "status": self.status
        }
