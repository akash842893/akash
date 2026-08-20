from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime
from typing import List
from backend.dependencies import get_db
from database.models import NotificationLog
from backend.services.auth import get_current_user

router = APIRouter(prefix="/api/v1", tags=["notifications"])

class NotificationResponseSchema(BaseModel):
    id: int
    timestamp: datetime
    channel: str
    subject: str
    message: str
    status: str

    class Config:
        from_attributes = True

@router.get("/notifications", response_model=List[NotificationResponseSchema])
async def get_notifications(
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Retrieves all notifications logged for the SRE operator session.
    """
    return db.query(NotificationLog).order_by(NotificationLog.timestamp.desc()).limit(50).all()

@router.post("/notifications/{notification_id}/read")
async def mark_as_read(
    notification_id: int,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Marks a specific notification log as read.
    """
    notif = db.query(NotificationLog).filter(NotificationLog.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    
    notif.status = "Read"
    db.commit()
    return {"status": "Success", "message": "Notification marked as read."}

@router.post("/notifications/clear")
async def clear_notifications(
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Clears all SRE notification logs from database.
    """
    try:
        db.query(NotificationLog).delete()
        db.commit()
        return {"status": "Success", "message": "All notifications cleared."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to clear notifications: {str(e)}")
