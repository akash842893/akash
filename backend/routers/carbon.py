from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from backend.dependencies import get_db
from backend.services.carbon_optimizer import CarbonOptimizerService
from backend.services.auth import get_current_user, RoleChecker

router = APIRouter(prefix="/api/v1", tags=["carbon"])

class CarbonActionSchema(BaseModel):
    action_name: str = Field(..., example="Queue Transition")

@router.get("/carbon/overview")
async def get_carbon_overview(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns global carbon scoring and footprint savings index.
    """
    return CarbonOptimizerService.get_carbon_summary(db)

@router.get("/carbon/recommendations")
async def get_green_region_recommendations(user: dict = Depends(get_current_user)):
    """
    Returns carbon-efficient region recommendations.
    """
    return CarbonOptimizerService.get_green_region_recommendations()

@router.get("/carbon/services")
async def get_service_power_profile(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns individual server power consumption and efficiency classifications.
    """
    return CarbonOptimizerService.get_service_power_profile(db)

@router.post("/carbon/action")
async def execute_carbon_optimization(
    payload: CarbonActionSchema, 
    db: Session = Depends(get_db),
    admin_user: dict = Depends(RoleChecker(["admin"]))
):
    """
    Instructs the backend to execute carbon-aware actions.
    Requires Admin privileges.
    """
    try:
        result = CarbonOptimizerService.execute_carbon_action(db, payload.action_name)
        return result
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Carbon optimization failed: {str(e)}")
