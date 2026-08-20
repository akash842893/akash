from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import json
from typing import List, Dict
from datetime import datetime
from backend.dependencies import get_db
from backend.services.auth import get_current_user
from database.models import SystemTelemetry

router = APIRouter(prefix="/api/v1/system", tags=["laptop-telemetry"])

@router.get("/latest")
async def get_latest_laptop_telemetry(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Retrieves the most recent system telemetry snapshot recorded from the SRE operator's laptop.
    """
    latest = db.query(SystemTelemetry).order_by(SystemTelemetry.timestamp.desc()).first()
    if not latest:
        raise HTTPException(status_code=404, detail="No system telemetry has been collected yet.")
    
    return {
        "id": latest.id,
        "timestamp": latest.timestamp.isoformat() + "Z",
        "hostname": latest.hostname,
        "os_version": latest.os_version,
        "boot_time": latest.boot_time,
        "uptime_seconds": latest.uptime,
        "cpu": {
            "usage_percent": latest.cpu_usage,
            "cores": latest.cpu_cores,
            "frequency_mhz": latest.cpu_frequency
        },
        "memory": {
            "total_bytes": latest.ram_total,
            "used_bytes": latest.ram_used,
            "available_bytes": latest.ram_available,
            "usage_percent": latest.ram_percent
        },
        "disk": {
            "total_bytes": latest.disk_total,
            "used_bytes": latest.disk_used,
            "free_bytes": latest.disk_free,
            "usage_percent": latest.disk_percent,
            "read_bytes": latest.disk_read_bytes,
            "write_bytes": latest.disk_write_bytes
        },
        "network": {
            "bytes_sent": latest.net_bytes_sent,
            "bytes_received": latest.net_bytes_recv,
            "upload_speed_mbps": latest.net_upload_speed,
            "download_speed_mbps": latest.net_download_speed
        }
    }

@router.get("/history")
async def get_laptop_telemetry_history(
    limit: int = 50,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Retrieves a historical list of system telemetry snapshots.
    """
    history = db.query(SystemTelemetry).order_by(SystemTelemetry.timestamp.desc()).limit(limit).all()
    result = []
    for h in history:
        result.append({
            "timestamp": h.timestamp.isoformat() + "Z",
            "cpu_usage": h.cpu_usage,
            "ram_percent": h.ram_percent,
            "disk_percent": h.disk_percent,
            "upload_speed": h.net_upload_speed,
            "download_speed": h.net_download_speed
        })
    return result

@router.get("/processes")
async def get_laptop_running_processes(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns top 10 CPU-consuming and top 10 Memory-consuming system processes.
    """
    latest = db.query(SystemTelemetry).order_by(SystemTelemetry.timestamp.desc()).first()
    if not latest:
        raise HTTPException(status_code=404, detail="No system process records found.")
    
    return {
        "timestamp": latest.timestamp.isoformat() + "Z",
        "running_processes_count": latest.running_processes_count,
        "top_cpu_consuming": json.loads(latest.top_cpu_processes),
        "top_memory_consuming": json.loads(latest.top_mem_processes)
    }

@router.get("/network")
async def get_laptop_network_telemetry(limit: int = 50, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns historical upload/download speeds and total data sent/received.
    """
    history = db.query(SystemTelemetry).order_by(SystemTelemetry.timestamp.desc()).limit(limit).all()
    return [{
        "timestamp": h.timestamp.isoformat() + "Z",
        "bytes_sent": h.net_bytes_sent,
        "bytes_received": h.net_bytes_recv,
        "upload_speed_mbps": h.net_upload_speed,
        "download_speed_mbps": h.net_download_speed
    } for h in history]

@router.get("/disk")
async def get_laptop_disk_telemetry(limit: int = 50, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns historical capacity, read/write speed, and current usage percent.
    """
    history = db.query(SystemTelemetry).order_by(SystemTelemetry.timestamp.desc()).limit(limit).all()
    return [{
        "timestamp": h.timestamp.isoformat() + "Z",
        "total_bytes": h.disk_total,
        "used_bytes": h.disk_used,
        "free_bytes": h.disk_free,
        "usage_percent": h.disk_percent,
        "read_bytes": h.disk_read_bytes,
        "write_bytes": h.disk_write_bytes
    } for h in history]

@router.get("/memory")
async def get_laptop_memory_telemetry(limit: int = 50, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns historical RAM utilization variables.
    """
    history = db.query(SystemTelemetry).order_by(SystemTelemetry.timestamp.desc()).limit(limit).all()
    return [{
        "timestamp": h.timestamp.isoformat() + "Z",
        "total_bytes": h.ram_total,
        "used_bytes": h.ram_used,
        "available_bytes": h.ram_available,
        "usage_percent": h.ram_percent
    } for h in history]

@router.get("/cpu")
async def get_laptop_cpu_telemetry(limit: int = 50, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns historical CPU workload stats.
    """
    history = db.query(SystemTelemetry).order_by(SystemTelemetry.timestamp.desc()).limit(limit).all()
    return [{
        "timestamp": h.timestamp.isoformat() + "Z",
        "usage_percent": h.cpu_usage,
        "cores": h.cpu_cores,
        "frequency_mhz": h.cpu_frequency
    } for h in history]
