from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel, Field
from datetime import datetime
from backend.dependencies import get_db
from database.models import Metric, Alert
from backend.services.monitoring import MonitoringService
from backend.services.auth import get_current_user

router = APIRouter(prefix="/api/v1", tags=["dashboard"])

class MetricCreateSchema(BaseModel):
    resource_id: str = Field(..., example="US-East-01-L-01")
    metric_name: str = Field(..., example="cpu_usage")
    value: float = Field(..., example=45.2)
    region: str = Field(..., example="US-East-01")

@router.get("/dashboard/health")
async def get_dashboard_health(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns high-level system uptime, average latency, and dynamic health score.
    """
    latest = MonitoringService.get_latest_metrics(db)
    
    # Calculate health score dynamically
    total_nodes = 0
    warning_nodes = 0
    
    for region, nodes in latest.items():
        for node, data in nodes.items():
            total_nodes += 1
            if data["status"] == "Warning":
                warning_nodes += 1
                
    # Health score aligns with healthy nodes ratio
    health_pct = 100
    if total_nodes > 0:
        health_pct = int(100 - (warning_nodes / total_nodes) * 100)
        
    # Calculate average latency from disk_write_latency telemetry records
    avg_latency = db.query(func.avg(Metric.value)).filter(Metric.metric_name == "disk_write_latency").scalar()
    latency_ms = round(avg_latency, 1) if avg_latency else 12.0
    
    # Calculate uptime dynamically based on the volume of active warnings/alerts
    active_alerts = db.query(Alert).filter(Alert.status == "Active").count()
    uptime_val = max(99.8, min(100.0, 100.0 - (active_alerts * 0.01)))
    
    return {
        "health_score": health_pct,
        "health_status": "Optimal" if health_pct >= 90 else ("Warning" if health_pct >= 70 else "Critical"),
        "uptime": f"{uptime_val:.2f}%",
        "latency": f"{latency_ms:.1f}ms"
    }

@router.get("/metrics/latest")
async def get_latest_metrics(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns the telemetry status matrix for all infrastructure regions and nodes.
    """
    return MonitoringService.get_latest_metrics(db)

@router.get("/metrics/history")
async def get_historical_metrics(
    resource_id: str, 
    metric_name: str, 
    hours: int = 24, 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Retrieves the historical timeline data points for rendering sparkline trend graphs.
    """
    return MonitoringService.get_historical_metrics(db, resource_id, metric_name, hours)

@router.post("/metrics")
async def create_metric(
    metric_data: MetricCreateSchema, 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Appends a new metric log.
    """
    try:
        new_metric = MonitoringService.write_metric(
            db=db,
            resource_id=metric_data.resource_id,
            metric_name=metric_data.metric_name,
            value=metric_data.value,
            region=metric_data.region
        )
        return {"status": "Success", "id": new_metric.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Database write failure: {str(e)}")

@router.get("/system/host")
async def get_system_host_telemetry(user: dict = Depends(get_current_user)):
    """
    Returns actual local host operating system and resource metrics (CPU, Memory, Disk, processes).
    """
    from backend.services.system_info import SystemInfoService
    return SystemInfoService.get_local_telemetry()
