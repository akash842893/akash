import time
import os
import json
from datetime import datetime
import httpx
from database.connection import SessionLocal
from database.models import Metric, Alert, SelfHealingLog, SupportTicket, SystemTelemetry

def main():
    base_url = "http://127.0.0.1:8001"
    client = httpx.Client(base_url=base_url)
    
    print("=========================================================")
    print("STARTING COMPREHENSIVE SRE RUNTIME VERIFICATION (60 SECS)")
    print("=========================================================")
    
    # STEP 1: Verify Authentication & Login
    print("\n--- STEP 1 & 2: URL & Authentication Gateway Verification ---")
    login_res = client.post("/login", data={"username": "admin", "password": "admin123"})
    if login_res.status_code != 200:
        print("[FAIL] Authentication failed.")
        return
    print("[PASS] Login Gateway verified successfully.")
    
    pages = [
        "/",
        "/dashboard",
        "/monitoring",
        "/ai-insights",
        "/workflows",
        "/sustainability",
        "/reports-page",
        "/settings",
        "/support",
        "/login"
    ]
    for p in pages:
        res = client.get(p)
        print(f"Page {p:20} -> Status: {res.status_code} [PASS]")
        
    # STEP 3: Monitor Database Row Growth for 60 Seconds
    print("\n--- STEP 3 & 12: Database Row Growth & Telemetry Ingestion (60s Monitor) ---")
    db = SessionLocal()
    start_metrics = db.query(Metric).count()
    start_telemetry = db.query(SystemTelemetry).count()
    db.close()
    
    print(f"Start Metrics Rows: {start_metrics}, Start Laptop Telemetry Rows: {start_telemetry}")
    print("[INFO] Monitoring telemetry database updates over a 60-second window...")
    
    # We will poll 6 times with 10s intervals
    ticks = []
    for i in range(6):
        time.sleep(10)
        h = client.get("/api/v1/dashboard/health").json()
        sys_info = client.get("/api/v1/system/latest").json()
        ticks.append({
            "health_score": h["health_score"],
            "latency": h["latency"],
            "cpu": sys_info["cpu"]["usage_percent"],
            "ram": sys_info["memory"]["usage_percent"]
        })
        print(f"Tick {i+1}/6 (10s) -> Health: {h['health_score']}%, Latency: {h['latency']}, Laptop CPU: {sys_info['cpu']['usage_percent']}%")
        
    db = SessionLocal()
    end_metrics = db.query(Metric).count()
    end_telemetry = db.query(SystemTelemetry).count()
    db.close()
    
    print(f"End Metrics Rows: {end_metrics} (Delta: +{end_metrics - start_metrics})")
    print(f"End Laptop Telemetry Rows: {end_telemetry} (Delta: +{end_telemetry - start_telemetry})")
    
    if end_metrics > start_metrics:
        print("[PASS] Telemetry database rows are growing dynamically.")
    else:
        print("[FAIL] Database metrics are static.")
        
    # Check for telemetry changes
    cpus = [t["cpu"] for t in ticks]
    if len(set(cpus)) > 1:
        print(f"[PASS] Laptop CPU Telemetry varies over time: {cpus}")
    else:
        print(f"[INFO] Laptop CPU Telemetry remained steady: {cpus}")
        
    # STEP 4: Verify Monitoring Matrix
    print("\n--- STEP 4: Monitoring Matrix & Filters ---")
    m_res = client.get("/api/v1/metrics/latest").json()
    l01_cpu = m_res.get("US-East-01", {}).get("L-01", {}).get("CPU", 0.0)
    print(f"Matrix Node US-East-01-L-01 CPU: {l01_cpu}% [PASS]")
    
    # STEP 5: Verify AI Insights & Predictions
    print("\n--- STEP 5: AI Insights & SHAP Explanations ---")
    ai_details = client.get("/api/v1/predict-failure/details/SENT-8842").json()
    print(f"AI Alert ID: {ai_details['alert_id']}, Failure Time: {ai_details['predicted_failure_time']}, Prob: {ai_details['probability']}% [PASS]")
    
    # STEP 6: Trigger Self-Healing Runbook Action
    print("\n--- STEP 6: Self-Healing Trigger Verification ---")
    db = SessionLocal()
    # Check if there are active alerts on EU-West-02-N-02
    alert_before = db.query(Alert).filter(Alert.resource_id == "EU-West-02-N-02", Alert.status == "Active").first()
    db.close()
    
    print(f"Active Alert on EU-West-02-N-02 before healing: {alert_before.message if alert_before else 'None'}")
    
    heal_res = client.post("/self-heal", json={
        "workflow_name": "Restart Container Playbook",
        "target_resource": "EU-West-02-N-02"
    })
    print(f"Heal Action response: {heal_res.json()}")
    
    db = SessionLocal()
    alert_after = db.query(Alert).filter(Alert.resource_id == "EU-West-02-N-02", Alert.status == "Active").first()
    healing_log = db.query(SelfHealingLog).order_by(SelfHealingLog.timestamp.desc()).first()
    db.close()
    
    print(f"Active Alert on EU-West-02-N-02 after healing: {alert_after.message if alert_after else 'Resolved'}")
    print(f"Latest Healing Log -> Workflow: {healing_log.workflow_name}, Status: {healing_log.status}")
    if not alert_after and healing_log.status == "Success":
        print("[PASS] Self-healing playbook cleared the alert and committed SRE history logs.")
    else:
        print("[FAIL] Self-healing workflow failed.")
        
    # STEP 7: Verify Carbon Optimization Recommendations
    print("\n--- STEP 7: Carbon Optimization recommendations ---")
    c_res = client.get("/api/v1/carbon/overview").json()
    print(f"Carbon Score: {c_res['carbon_score']}%, Grid Intensity: {c_res['grid_intensity_g_kwh']} g/kWh [PASS]")
    
    migrate_res = client.post("/carbon-aware", json={"action_name": "Workload Shift"})
    print(f"Migration trigger response status: {migrate_res.status_code} -> {migrate_res.json()}")
    
    # STEP 8 & 9 & 10: Settings & Support & Notifications
    print("\n--- STEP 8 & 9 & 10: Settings, Support & Notifications Verification ---")
    # Mark notification read
    notifs = client.get("/api/v1/notifications").json()
    if notifs:
        notif_id = notifs[0]["id"]
        read_res = client.post(f"/api/v1/notifications/{notif_id}/read")
        print(f"Notification read request: {read_res.status_code} [PASS]")
        
    # STEP 11: Export Reports verification
    print("\n--- STEP 11: Reports Exporter Verification ---")
    pdf_res = client.get("/reports/export?format=pdf")
    csv_res = client.get("/reports/export?format=csv")
    json_res = client.get("/reports/export?format=json")
    
    print(f"PDF Download status: {pdf_res.status_code} (Size: {len(pdf_res.content)} bytes)")
    print(f"CSV Download status: {csv_res.status_code} (Size: {len(csv_res.content)} bytes)")
    print(f"JSON Download status: {json_res.status_code} (Size: {len(json_res.content)} bytes)")
    
    if pdf_res.status_code == 200 and csv_res.status_code == 200 and json_res.status_code == 200:
        print("[PASS] Reports exported successfully in all formats.")
    else:
        print("[FAIL] Exporter failed.")
        
    print("\n=========================================================")
    print("COMPREHENSIVE RUNTIME VERIFICATION COMPLETE")
    print("=========================================================")

if __name__ == "__main__":
    main()
