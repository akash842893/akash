from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import json
import uuid
import random

from backend.dependencies import get_db, get_ml_model
from database.models import PredictionHistory, Alert
from machine_learning.explainability import explain_prediction
from backend.config import logger
from backend.services.auth import get_current_user
import pandas as pd

router = APIRouter(prefix="/api/v1", tags=["prediction"])

class TelemetryPayloadSchema(BaseModel):
    resource_id: str = Field(..., example="EU-West-02-N-02")
    heap_memory_growth_rate: float = Field(..., example=88.4)
    gc_frequency_deviation: float = Field(..., example=12.4)
    active_thread_count_overflow: int = Field(..., example=8402)
    memory_swap_usage: float = Field(..., example=2.4)
    cpu_usage: float = Field(..., example=82.0)
    disk_write_latency: float = Field(..., example=5.8)

@router.get("/predict-failure/latest")
async def get_latest_predictions(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Returns the latest predictive alerts.
    """
    predictions = db.query(PredictionHistory).filter(PredictionHistory.status == "Active").all()
    result = []
    for p in predictions:
        result.append({
            "alert_id": p.alert_id,
            "resource_id": p.resource_id,
            "probability": int(p.probability * 100),
            "predicted_failure_time": p.predicted_failure_time.isoformat(),
            "explanation": json.loads(p.explanation_json)
        })
    return result

@router.get("/predict-failure/details/{alert_id}")
async def get_prediction_details(alert_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Retrieves local SHAP explainability weights, confidence values, 
    and estimated failure timeline for a specific alert ID.
    """
    p = db.query(PredictionHistory).filter(PredictionHistory.alert_id == alert_id).first()
    if not p:
        # Fallback to seed details if it's the target #SENT-8842 to guarantee UI works
        if alert_id == "SENT-8842" or alert_id == "#SENT-8842":
            p = db.query(PredictionHistory).filter(PredictionHistory.alert_id == "#SENT-8842").first()
            
        if not p:
            raise HTTPException(status_code=404, detail="Alert details not found")
            
    return {
        "alert_id": p.alert_id,
        "resource_id": p.resource_id,
        "probability": int(p.probability * 100),
        "predicted_failure_time": p.predicted_failure_time.isoformat(),
        "time_to_failure_minutes": max(0.0, round((p.predicted_failure_time - datetime.utcnow()).total_seconds() / 60.0, 1)),
        "explanation": json.loads(p.explanation_json),
        "model_version": "XAI-Pro v2.4",
        "status": p.status
    }

@router.get("/predict-failure/features/{alert_id}")
async def get_prediction_features(alert_id: str, db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Computes dynamic baseline telemetry differences, current utilization spikes,
    and deviation percentages for SRE Root Cause table.
    """
    from database.models import Metric
    from sqlalchemy import func
    
    p = db.query(PredictionHistory).filter(PredictionHistory.alert_id == alert_id).first()
    if not p:
        if alert_id == "SENT-8842" or alert_id == "#SENT-8842":
            p = db.query(PredictionHistory).filter(PredictionHistory.alert_id == "#SENT-8842").first()
        if not p:
            raise HTTPException(status_code=404, detail="Alert not found")
            
    explanation_data = json.loads(p.explanation_json)
    
    feature_meta = {
        "heap_memory_growth_rate": {"unit": "MB/s", "bar": "bg-error"},
        "gc_frequency_deviation": {"unit": "Hz", "bar": "bg-error"},
        "active_thread_count_overflow": {"unit": "", "bar": "bg-tertiary"},
        "memory_swap_usage": {"unit": "%", "bar": "bg-tertiary"},
        "cpu_usage": {"unit": "%", "bar": "bg-primary"},
        "disk_write_latency": {"unit": "ms", "bar": "bg-primary"}
    }
    
    dynamic_features = []
    for key, meta in feature_meta.items():
        latest_val_rec = db.query(Metric.value).filter(
            Metric.resource_id == p.resource_id, 
            Metric.metric_name == key
        ).order_by(Metric.timestamp.desc()).first()
        
        val = latest_val_rec[0] if latest_val_rec else 0.0
        
        avg_val = db.query(func.avg(Metric.value)).filter(Metric.metric_name == key).scalar()
        baseline = avg_val if avg_val is not None else 1.0
        
        if baseline != 0:
            dev_pct = ((val - baseline) / baseline) * 100
        else:
            dev_pct = 0.0
            
        sign = "+" if dev_pct >= 0 else ""
        
        dynamic_features.append({
            "name": key,
            "key": key,
            "unit": meta["unit"],
            "val": f"{val:.1f} {meta['unit']}".strip(),
            "baseline": f"{baseline:.1f} {meta['unit']}".strip(),
            "dev": f"{sign}{dev_pct:.1f}%",
            "bar": meta["bar"],
            "weight_pct": explanation_data.get(key, {}).get("weight_pct", 10)
        })
        
    return dynamic_features

@router.post("/predict-failure")
async def predict_failure(
    payload: TelemetryPayloadSchema, 
    db: Session = Depends(get_db),
    ml_assets: tuple = Depends(get_ml_model),
    user: dict = Depends(get_current_user)
):
    """
    Trigger classification inference on dynamic telemetry.
    Saves predictions, computes SHAP weights, and triggers SRE alerts.
    """
    try:
        features = {
            "heap_memory_growth_rate": payload.heap_memory_growth_rate,
            "gc_frequency_deviation": payload.gc_frequency_deviation,
            "active_thread_count_overflow": payload.active_thread_count_overflow,
            "memory_swap_usage": payload.memory_swap_usage,
            "cpu_usage": payload.cpu_usage,
            "disk_write_latency": payload.disk_write_latency
        }
        
        # Use injected ML assets
        model, scaler = ml_assets
        
        # Calculate explanation weights & prediction probability using pre-loaded assets
        explanation = explain_prediction(features, model=model, scaler=scaler)
        
        features_order = [
            "heap_memory_growth_rate",
            "gc_frequency_deviation",
            "active_thread_count_overflow",
            "memory_swap_usage",
            "cpu_usage",
            "disk_write_latency"
        ]
        features_df = pd.DataFrame([features])[features_order]
        scaled_features = scaler.transform(features_df)
        prob = float(model.predict_proba(scaled_features)[0][1])
        label = int(model.predict(scaled_features)[0])
        
        alert_id = f"#SENT-{random.randint(1000, 9999)}"
        predicted_failure_time = datetime.utcnow() + timedelta(minutes=45)
        
        # If predicted anomaly is positive, write alert
        if label == 1 or prob >= 0.5:
            db.add(Alert(
                severity="Critical",
                status="Active",
                message=f"Memory leak anomaly predicted on {payload.resource_id}. Prob: {prob*100:.1f}%. Runbook recommended.",
                resource_id=payload.resource_id,
                created_at=datetime.utcnow()
            ))
            
            # Save prediction history in DB
            db.add(PredictionHistory(
                timestamp=datetime.utcnow(),
                alert_id=alert_id,
                resource_id=payload.resource_id,
                predicted_failure_time=predicted_failure_time,
                probability=prob,
                explanation_json=json.dumps(explanation),
                status="Active"
            ))
            db.commit()
            logger.info(f"Anomaly detected! Created Alert {alert_id} for resource {payload.resource_id}")
            
        return {
            "alert_id": alert_id if (label == 1 or prob >= 0.5) else None,
            "is_anomaly": bool(label == 1 or prob >= 0.5),
            "probability": prob,
            "explanation": explanation
        }
    except Exception as e:
        db.rollback()
        logger.error(f"Inference pipeline execution error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Inference failure: {str(e)}")
