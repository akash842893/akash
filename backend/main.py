import asyncio
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request, BackgroundTasks, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from backend.config import settings, logger
from backend.middleware import RequestLoggingMiddleware
from backend.dependencies import get_db
from database.connection import engine, SessionLocal, Base
from database.models import Alert, PredictionHistory, SystemEvent
from machine_learning.trainer import load_model_assets
from backend.routers import pages, dashboard, predict, healing, carbon, settings as settings_router, support, notifications, system
from backend.services.auth import get_current_user, RoleChecker

from backend.services.monitoring import MonitoringService
from backend.services.healing_orchestrator import HealingOrchestratorService
from backend.services.carbon_optimizer import CarbonOptimizerService
from backend.services.reporter import ReporterService

# Asynchronous background loop for live telemetry simulation
bg_tasks = []
scheduler_state = {"running": True}

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup Events
    logger.info("Initializing Cloud Sentinel Optimization Framework...")
    
    # 0. Verify/Create Database Tables
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables verified/created successfully.")
    except Exception as e:
        logger.critical(f"Database table verification/creation failed: {str(e)}")
        
    # 1. Verify DB Connectivity
    try:
        from sqlalchemy import text
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        logger.info("Database connectivity verified successfully.")
        
        # 1.5 Seed Metrics if empty
        from database.models import Metric
        from backend.services.monitoring import REGIONS_NODES
        import random
        
        metrics_count = db.query(Metric).count()
        if metrics_count == 0:
            logger.info("Database seed check: metrics table is empty! Seeding 24 hours of initial telemetry data...")
            now = datetime.utcnow()
            for region, nodes in REGIONS_NODES.items():
                for node in nodes:
                    resource_id = f"{region}-{node}"
                    for hour in range(24):
                        ts = now - timedelta(hours=24 - hour)
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="cpu_usage", value=random.uniform(25.0, 45.0), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="memory_usage", value=random.uniform(35.0, 55.0), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="disk_usage", value=40.0, region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="network_usage", value=random.uniform(15.0, 35.0), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="heap_memory_growth_rate", value=random.uniform(8.0, 16.0), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="gc_frequency_deviation", value=random.uniform(0.15, 0.45), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="active_thread_count_overflow", value=float(random.randint(900, 1300)), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="memory_swap_usage", value=random.uniform(0.02, 0.08), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="disk_write_latency", value=random.uniform(1.2, 2.2), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="disk_read_speed", value=random.uniform(30.0, 60.0), region=region))
                        db.add(Metric(timestamp=ts, resource_id=resource_id, metric_name="disk_write_speed", value=random.uniform(15.0, 30.0), region=region))
            db.commit()
            logger.info("Database seeding completed.")
        else:
            logger.info(f"Database seed check: metrics table is already populated ({metrics_count} records).")
            
        db.close()
    except Exception as e:
        logger.critical(f"Database connectivity/seeding check failed: {str(e)}")
        
    # 2. Pre-train or load ML model
    try:
        load_model_assets()
    except Exception as e:
        logger.error(f"ML model loading/training on startup failed: {str(e)}")
        
    # 3. Start Telemetry Schedulers
    scheduler_state["running"] = True
    from backend.services.scheduler import telemetry_simulator_loop
    from backend.services.system_telemetry import local_system_telemetry_loop
    bg_tasks.append(asyncio.create_task(telemetry_simulator_loop(scheduler_state)))
    bg_tasks.append(asyncio.create_task(local_system_telemetry_loop(scheduler_state)))
    
    yield
    
    # Shutdown Events
    logger.info("Stopping background tasks and shutting down framework...")
    scheduler_state["running"] = False
    for task in bg_tasks:
        task.cancel()
    for task in bg_tasks:
        try:
            await task
        except asyncio.CancelledError:
            pass
    logger.info("Shutdown sequence complete.")

# Initialize FastAPI App
app = FastAPI(
    title=settings.APP_NAME,
    description="Explainable AI-Driven Self-Healing Cloud Optimization Framework API Specs",
    version="1.0.0",
    lifespan=lifespan,
    debug=settings.DEBUG
)

@app.post("/login", tags=["authentication"])
async def login(username: str = Form(...), password: str = Form(...)):
    """
    SRE Operator Login Gateway. Issues a JWT cookie on success.
    """
    from backend.services.auth import verify_user, create_jwt_token, SECRET_KEY
    user = verify_user(username, password)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication failed. Invalid username or password.")
        
    # Generate token
    token = create_jwt_token(user, SECRET_KEY)
    
    response = JSONResponse(content={"status": "Success", "role": user["role"]})
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=3600,
        samesite="lax",
        secure=False
    )
    return response

@app.post("/logout", tags=["authentication"])
async def logout():
    """
    Invalidates SRE operator token cookie.
    """
    response = JSONResponse(content={"status": "Success", "message": "Logged out successfully"})
    response.delete_cookie("access_token")
    return response

# CORS configurations
if settings.CORS_ORIGINS == "*":
    origins = ["*"]
else:
    origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request logger middleware
app.add_middleware(RequestLoggingMiddleware)

# Mount static asset assets directory
app.mount("/assets", StaticFiles(directory=settings.ASSETS_DIR), name="assets")

# Include modular API routers
app.include_router(pages.router)
app.include_router(dashboard.router)
app.include_router(predict.router)
app.include_router(healing.router)
app.include_router(carbon.router)
app.include_router(settings_router.router)
app.include_router(support.router)
app.include_router(notifications.router)
app.include_router(system.router)

# =====================================================================
# Top-level API Endpoints (Direct match for Step 9 REST specification)
# =====================================================================

@app.get("/health", tags=["system"])
async def get_system_health(db: Session = Depends(get_db)):
    """
    Detailed health check monitoring application layers.
    """
    try:
        # Check DB connection
        db.execute(Base.metadata.tables["metrics"].select().limit(1))
        db_ok = True
    except Exception:
        db_ok = False
        
    # Check ML model loaded
    try:
        load_model_assets()
        ml_ok = True
    except Exception:
        ml_ok = False
        
    status = "healthy" if (db_ok and ml_ok) else "degraded"
    
    return {
        "status": status,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "components": {
            "sqlite_database": "connected" if db_ok else "disconnected",
            "anomaly_predictor": "loaded" if ml_ok else "unloaded",
            "telemetry_daemon": "active" if scheduler_state.get("running") else "inactive"
        }
    }

@app.get("/dashboard", response_class=HTMLResponse, tags=["pages"])
async def get_dashboard(request: Request, user: dict = Depends(get_current_user)):
    """
    Alias to serve the HTML Executive Dashboard template.
    """
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory=settings.TEMPLATES_DIR)
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/metrics", tags=["metrics"])
async def get_metrics_list(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Retrieves all metric instances currently in the store (capped at latest 100).
    """
    from database.models import Metric
    metrics = db.query(Metric).order_by(Metric.timestamp.desc()).limit(100).all()
    return [{"id": m.id, "resource": m.resource_id, "metric": m.metric_name, "value": m.value, "time": m.timestamp} for m in metrics]

@app.get("/metrics/latest", tags=["metrics"])
async def get_metrics_latest_redirect(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Alias for /api/v1/metrics/latest.
    """
    return MonitoringService.get_latest_metrics(db)

@app.get("/metrics/history", tags=["metrics"])
async def get_metrics_history_redirect(
    resource_id: str, 
    metric_name: str, 
    hours: int = 24, 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Alias for /api/v1/metrics/history.
    """
    return MonitoringService.get_historical_metrics(db, resource_id, metric_name, hours)

@app.post("/metrics", tags=["metrics"])
async def post_metrics_redirect(
    metric_data: dashboard.MetricCreateSchema, 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Alias for POST /api/v1/metrics.
    """
    return await dashboard.create_metric(metric_data, db, user)

@app.post("/predict-failure", tags=["prediction"])
async def post_predict_failure_redirect(
    payload: predict.TelemetryPayloadSchema, 
    db: Session = Depends(get_db),
    ml_assets: tuple = Depends(predict.get_ml_model),
    user: dict = Depends(get_current_user)
):
    """
    Alias for POST /api/v1/predict-failure.
    """
    return await predict.predict_failure(payload, db, ml_assets, user)

@app.post("/self-heal", tags=["self-healing"])
async def post_self_heal_redirect(
    payload: healing.HealingRequestSchema, 
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    admin_user: dict = Depends(RoleChecker(["admin"]))
):
    """
    Alias for POST /api/v1/self-heal.
    """
    return await healing.trigger_self_healing(payload, background_tasks, db, admin_user)

@app.post("/carbon-aware", tags=["carbon"])
async def post_carbon_aware_redirect(
    payload: carbon.CarbonActionSchema, 
    db: Session = Depends(get_db),
    admin_user: dict = Depends(RoleChecker(["admin"]))
):
    """
    Alias for POST /api/v1/carbon/action.
    """
    return await carbon.execute_carbon_optimization(payload, db, admin_user)

@app.get("/alerts", tags=["alerts"])
async def get_all_alerts(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Retrieves all SRE infrastructure alerts from database.
    """
    alerts = db.query(Alert).order_by(Alert.created_at.desc()).all()
    return [{"id": a.id, "severity": a.severity, "status": a.status, "message": a.message, "resource": a.resource_id, "created_at": a.created_at} for a in alerts]

@app.post("/alerts", tags=["alerts"])
async def create_custom_alert(
    message: str, 
    resource_id: str, 
    severity: str = "Warning", 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Creates a new custom infrastructure alert.
    """
    alert = Alert(
        severity=severity,
        status="Active",
        message=message,
        resource_id=resource_id,
        created_at=datetime.utcnow()
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return {"status": "Success", "id": alert.id}

@app.post("/alerts/{alert_id}/silence", tags=["alerts"])
async def silence_alert_endpoint(
    alert_id: str, 
    duration_minutes: int = 60, 
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Silences an alert, updating its status to Silenced in the database.
    """
    pred = db.query(PredictionHistory).filter(PredictionHistory.alert_id == alert_id).first()
    if pred:
        pred.status = "Silenced"
    alert = db.query(Alert).filter(Alert.resource_id == (pred.resource_id if pred else alert_id)).first()
    if alert:
        alert.status = "Silenced"
    
    db.commit()
    return {"status": "Success", "message": f"Alert {alert_id} successfully silenced."}

@app.post("/alerts/{alert_id}/acknowledge", tags=["alerts"])
async def acknowledge_alert_endpoint(
    alert_id: str,
    db: Session = Depends(get_db),
    user: dict = Depends(get_current_user)
):
    """
    Acknowledges an alert, updating its status to Acknowledged.
    """
    pred = db.query(PredictionHistory).filter(PredictionHistory.alert_id == alert_id).first()
    if pred:
        pred.status = "Acknowledged"
    alert = db.query(Alert).filter(Alert.resource_id == (pred.resource_id if pred else alert_id)).first()
    if alert:
        alert.status = "Acknowledged"
    db.commit()
    return {"status": "Success", "message": f"Alert {alert_id} successfully acknowledged."}

@app.get("/reports", tags=["reports"])
async def get_system_report(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Compiles operational telemetry metrics, self-healing events, and CO2 counts 
    to generate an optimization audit report.
    """
    return ReporterService.generate_system_report(db)

@app.get("/reports/export", tags=["reports"])
async def export_system_report(
    format: str = "json", 
    db: Session = Depends(get_db), 
    user: dict = Depends(get_current_user)
):
    """
    Generates and exports SRE reports in PDF, CSV, or JSON formats.
    """
    from fastapi.responses import Response
    report_data = ReporterService.generate_system_report(db)
    
    if format == "csv":
        csv_data = ReporterService.export_csv_report(report_data)
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=sre_audit_report_{report_data['report_id']}.csv"}
        )
    elif format == "pdf":
        pdf_data = ReporterService.export_pdf_report(report_data)
        return Response(
            content=pdf_data,
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename=sre_audit_report_{report_data['report_id']}.pdf"}
        )
    
    return JSONResponse(content=report_data)

@app.get("/analytics", tags=["analytics"])
async def get_system_analytics(db: Session = Depends(get_db), user: dict = Depends(get_current_user)):
    """
    Detailed explanation history analytics.
    """
    hist = db.query(PredictionHistory).order_by(PredictionHistory.timestamp.desc()).limit(50).all()
    result = []
    for h in hist:
        result.append({
            "alert_id": h.alert_id,
            "resource_id": h.resource_id,
            "probability": h.probability,
            "failure_time": h.predicted_failure_time.isoformat(),
            "explanation": json.loads(h.explanation_json),
            "status": h.status
        })
    return result
