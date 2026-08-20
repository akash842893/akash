from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Dict, Any
from backend.dependencies import get_db
from database.models import SystemSetting, AuditLog
from backend.services.auth import get_current_user

router = APIRouter(prefix="/api/v1", tags=["settings"])

class SettingsUpdateSchema(BaseModel):
    settings: Dict[str, str]

@router.get("/settings")
async def get_settings(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Retrieves all persisted SRE system configurations.
    """
    settings_records = db.query(SystemSetting).all()
    # Group by category for structured representation
    result = {}
    for s in settings_records:
        if s.category not in result:
            result[s.category] = []
        result[s.category].append({
            "key": s.key,
            "value": s.value,
            "description": s.description
        })
    return result

@router.post("/settings")
async def update_settings(
    payload: SettingsUpdateSchema,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Updates the system settings in bulk and logs the action in AuditLog.
    """
    # Verify administrator role permissions
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden. Only Administrators can update SRE settings.")

    try:
        for key, value in payload.settings.items():
            setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
            if setting:
                setting.value = str(value)
            else:
                # Add new setting dynamically if requested
                db.add(SystemSetting(key=key, value=str(value), category="General"))
        
        # Log to AuditLog
        db.add(AuditLog(
            user_id=user.get("username", "admin"),
            action=f"Updated system settings: {list(payload.settings.keys())}",
            ip_address="127.0.0.1"
        ))
        
        db.commit()
        return {"status": "Success", "message": "System configurations updated successfully."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to save settings: {str(e)}")
