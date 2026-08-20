from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from backend.dependencies import get_db
from backend.services.healing_orchestrator import HealingOrchestratorService
from database.connection import SessionLocal
from backend.services.auth import get_current_user, RoleChecker

router = APIRouter(prefix="/api/v1", tags=["self-healing"])

class HealingRequestSchema(BaseModel):
    workflow_name: str = Field(..., example="Restart Container Playbook")
    target_resource: str = Field(..., example="EU-West-02-N-02")

def run_healing_task(workflow_name: str, target_resource: str):
    db = SessionLocal()
    try:
        HealingOrchestratorService.execute_healing(
            db=db,
            workflow_name=workflow_name,
            target_resource=target_resource
        )
    except Exception as e:
        import logging
        logging.getLogger("cloud_sentinel").error(f"Background healing execution failure: {str(e)}")
    finally:
        db.close()

@router.get("/self-heal/playbooks")
async def get_active_playbooks(user: dict = Depends(get_current_user)):
    """
    Returns configured self-healing automation runbooks.
    """
    return HealingOrchestratorService.get_playbooks()

@router.get("/self-heal/history")
async def get_remediation_history(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns logs of historical self-healing executions.
    """
    return HealingOrchestratorService.get_remediation_history(db)

@router.get("/self-heal/summary")
async def get_healing_summary(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns aggregate performance and recovery diagnostics for self-healing playbooks.
    """
    return HealingOrchestratorService.get_healing_summary(db)

@router.post("/self-heal")
async def trigger_self_healing(
    payload: HealingRequestSchema, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin_user: dict = Depends(RoleChecker(["admin"]))
):
    """
    Manually triggers self-healing execution on a target resource.
    Requires Admin privileges.
    """
    background_tasks.add_task(
        run_healing_task,
        payload.workflow_name,
        payload.target_resource
    )
    return {
        "status": "Success",
        "workflow": payload.workflow_name,
        "target": payload.target_resource,
        "action": "Triggered in background. Re-establishing normal states.",
        "time_saved": "45m" if "Restart" in payload.workflow_name else "12m"
    }
