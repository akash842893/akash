from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Dict
from backend.dependencies import get_db
from database.models import SupportTicket
from backend.services.auth import get_current_user

router = APIRouter(prefix="/api/v1", tags=["support"])

class TicketCreateSchema(BaseModel):
    category: str = Field(..., example="Bug")  # Bug, Feature, Support, Question
    subject: str = Field(..., max_length=150, example="Memory Leak Alert Trigger Latency")
    description: str = Field(..., min_length=10, example="The auto-remediation playbooks are lagging on restart...")
    contact_email: str = Field(..., example="operator@cloudsentinel.com")

class TicketResponseSchema(BaseModel):
    id: int
    timestamp: datetime
    category: str
    subject: str
    description: str
    contact_email: str
    status: str

    class Config:
        from_attributes = True

@router.post("/support/ticket")
async def create_ticket(
    ticket_data: TicketCreateSchema,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Submits a Support ticket, storing it in the sqlite/postgres DB.
    """
    try:
        new_ticket = SupportTicket(
            category=ticket_data.category,
            subject=ticket_data.subject,
            description=ticket_data.description,
            contact_email=ticket_data.contact_email,
            status="Open"
        )
        db.add(new_ticket)
        db.commit()
        return {"status": "Success", "ticket_id": new_ticket.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to submit support ticket: {str(e)}")

@router.get("/support/tickets", response_model=List[TicketResponseSchema])
async def list_tickets(
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Lists support tickets (Admin SRE only).
    """
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Access denied. Administrators only.")
    
    return db.query(SupportTicket).order_by(SupportTicket.timestamp.desc()).all()
