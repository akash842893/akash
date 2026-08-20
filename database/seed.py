import os
import sys
import json
from datetime import datetime, timedelta
import random

# Add root folder to sys.path to allow running direct
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import engine, Base, SessionLocal
from database.models import Metric, PredictionHistory, Alert, SelfHealingLog, CarbonOptimization, SystemEvent, SystemSetting, NotificationLog

REGIONS = {
    "US-East-01": ["L-01", "L-02", "L-03", "L-04"],
    "EU-West-02": ["N-01", "N-02", "N-03", "N-04"],
    "Asia-South-03": ["S-01", "S-02", "S-03", "S-04"]
}

METRIC_NAMES = [
    "cpu_usage",
    "heap_memory_growth_rate",
    "gc_frequency_deviation",
    "active_thread_count_overflow",
    "memory_swap_usage",
    "disk_write_latency"
]

def seed_database():
    print("Initializing SQLite database tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    now = datetime.utcnow()
    
    # Purge existing operational tables to make seeding idempotent
    db.query(Alert).delete()
    db.query(PredictionHistory).delete()
    db.query(SelfHealingLog).delete()
    db.query(CarbonOptimization).delete()
    db.query(SystemEvent).delete()
    db.query(NotificationLog).delete()
    db.commit()
    
    # Seed default system settings first
    print("Seeding default system settings...")
    default_settings = [
        {"key": "auto_refresh", "value": "true", "category": "Monitoring", "description": "Enable live data auto-refresh"},
        {"key": "refresh_interval_seconds", "value": "5", "category": "Monitoring", "description": "Metrics pull interval in seconds"},
        {"key": "cpu_threshold", "value": "75.0", "category": "Monitoring", "description": "Alert CPU threshold percent"},
        {"key": "memory_threshold", "value": "80.0", "category": "Monitoring", "description": "Alert Heap Memory threshold percent"},
        {"key": "prediction_threshold", "value": "85.0", "category": "AI", "description": "Failure probability trigger threshold"},
        {"key": "data_retention_days", "value": "30", "category": "General", "description": "Telemetry logs storage retention period"},
        {"key": "theme", "value": "dark", "category": "General", "description": "Console interface visual mode"},
        {"key": "enable_email_alerts", "value": "false", "category": "Notifications", "description": "Send email alert notifications"},
        {"key": "enable_slack_alerts", "value": "false", "category": "Notifications", "description": "Send Slack webhook alerts"},
        {"key": "slack_webhook_url", "value": "", "category": "Notifications", "description": "Slack webhook URL target"}
    ]
    
    for s in default_settings:
        existing = db.query(SystemSetting).filter(SystemSetting.key == s["key"]).first()
        if not existing:
            db.add(SystemSetting(
                key=s["key"],
                value=s["value"],
                category=s["category"],
                description=s["description"]
            ))
    db.commit()

    # Check if we have already seeded metrics
    if db.query(Metric).first() is not None:
        print("Database already contains metrics data. skipping metrics seeding.")
    else:
        print("Seeding realistic historical metrics...")
        
        # Seed metrics for the last 24 hours (hourly samples)
        for hour_offset in range(24, 0, -1):
            timestamp = now - timedelta(hours=hour_offset)
            
            for region, nodes in REGIONS.items():
                for node in nodes:
                    # Node N-02 in EU-West-02 will show deteriorating performance leading to the memory leak prediction
                    is_anomalous_node = (region == "EU-West-02" and node == "N-02")
                    
                    # Baseline metrics
                    if is_anomalous_node:
                        # Metrics get progressively worse over the 24h period
                        progression = (24 - hour_offset) / 24.0 # 0.0 to 1.0
                        cpu = 40.0 + progression * 42.0         # 40% -> 82%
                        growth = 20.0 + progression * 68.0      # 20MB/s -> 88MB/s
                        gc_dev = 1.0 + progression * 11.4       # 1Hz -> 12.4Hz
                        threads = 1500 + int(progression * 6902) # 1500 -> 8402
                        swap = 0.1 + progression * 2.3          # 0.1% -> 2.4%
                        disk = 2.0 + progression * 3.8          # 2.0ms -> 5.8ms
                    else:
                        # Normal random fluctuations
                        cpu = random.uniform(20.0, 55.0)
                        growth = random.uniform(5.0, 18.0)
                        gc_dev = random.uniform(0.1, 0.5)
                        threads = random.randint(800, 1400)
                        swap = random.uniform(0.01, 0.2)
                        disk = random.uniform(1.2, 3.2)
                    
                    # Write to database
                    values = {
                        "cpu_usage": cpu,
                        "heap_memory_growth_rate": growth,
                        "gc_frequency_deviation": gc_dev,
                        "active_thread_count_overflow": threads,
                        "memory_swap_usage": swap,
                        "disk_write_latency": disk
                    }
                    
                    for metric_name, val in values.items():
                        db.add(Metric(
                            timestamp=timestamp,
                            resource_id=f"{region}-{node}",
                            metric_name=metric_name,
                            value=float(val),
                            region=region
                        ))
                    
    # Seed current warning alert for EU-West-02-N-02 (the anomalous node)
    print("Seeding alerts and predictions...")
    db.add(Alert(
        severity="Critical",
        status="Active",
        message="Predicted memory leak in 45m. Node EU-West-02-N-02 is experiencing severe GC thrashing.",
        resource_id="EU-West-02-N-02",
        created_at=now
    ))
    
    # SHAP weights explanation matches frontend exactly
    explanation = {
        "gc_frequency_deviation": {"shap_value": 0.34, "weight_pct": 62.0, "direction": "positive"},
        "heap_memory_growth_rate": {"shap_value": 0.28, "weight_pct": 40.0, "direction": "positive"},
        "active_thread_count_overflow": {"shap_value": 0.12, "weight_pct": 45.0, "direction": "positive"},
        "memory_swap_usage": {"shap_value": 0.05, "weight_pct": 12.0, "direction": "positive"},
        "cpu_usage": {"shap_value": 0.02, "weight_pct": 8.0, "direction": "positive"},
        "disk_write_latency": {"shap_value": -0.05, "weight_pct": 4.0, "direction": "negative"}
    }
    
    db.add(PredictionHistory(
        timestamp=now,
        alert_id="#SENT-8842",
        resource_id="EU-West-02-N-02",
        predicted_failure_time=now + timedelta(minutes=45),
        probability=0.94,
        explanation_json=json.dumps(explanation),
        status="Active"
    ))
    
    # Seed Remediation History (Self-Healing logs)
    print("Seeding self-healing logs...")
    db.add(SelfHealingLog(
        timestamp=now - timedelta(hours=2),
        workflow_name="Restart Container Playbook",
        target_resource="EU-West-02-N-01",
        action_taken="Container docker-compose scale check, service restarted via recovery daemon.",
        status="Success",
        time_saved_minutes=45
    ))
    db.add(SelfHealingLog(
        timestamp=now - timedelta(minutes=5),
        workflow_name="Clear Heap Cache Playbook",
        target_resource="US-East-01-L-03",
        action_taken="Triggered manual JVM Garbage Collector execution. Cleared 1.4GB of unreferenced heap objects.",
        status="Success",
        time_saved_minutes=12
    ))
    db.add(SelfHealingLog(
        timestamp=now - timedelta(days=1),
        workflow_name="Scale Up Resource Pool",
        target_resource="Asia-South-03-S-01",
        action_taken="Autoscaling scale-out node pool addition triggered. Increased node count from 2 to 4.",
        status="Success",
        time_saved_minutes=90
    ))
    
    # Seed Carbon footprint details (matching dashboard table)
    print("Seeding carbon metrics...")
    services = [
        {"name": "payment-processor-prod", "res": "res-9082", "wattage": 240.0, "intensity": 342.0, "efficiency": "55% (Low)", "impact": 420.0},
        {"name": "auth-service-replica", "res": "res-7721", "wattage": 85.0, "intensity": 180.0, "efficiency": "88% (High)", "impact": 45.0},
        {"name": "analytics-aggregator-heavy", "res": "res-3142", "wattage": 620.0, "intensity": 24.0, "efficiency": "94% (V.High)", "impact": 12.0},
        {"name": "reporting-db-mirror", "res": "res-1109", "wattage": 150.0, "intensity": 220.0, "efficiency": "72% (Med)", "impact": 180.0}
    ]
    
    for s in services:
        db.add(CarbonOptimization(
            timestamp=now,
            resource_id=s["res"],
            service_name=s["name"],
            wattage=s["wattage"],
            intensity_g_kwh=s["intensity"],
            carbon_impact_g_h=s["impact"],
            efficiency_class=s["efficiency"]
        ))
        
    # Seed system events
    print("Seeding system events...")
    db.add(SystemEvent(
        timestamp=now - timedelta(hours=3),
        event_type="UserAction",
        description="Akash D initiated optimization audit on region EU-West-02.",
        severity="Info"
    ))
    db.add(SystemEvent(
        timestamp=now - timedelta(hours=2),
        event_type="Remediation",
        description="Self-healing workflow 'Restart Container Playbook' executed successfully on EU-West-02-N-01.",
        severity="Info"
    ))
    db.add(SystemEvent(
        timestamp=now - timedelta(minutes=5),
        event_type="Remediation",
        description="Self-healing workflow 'Clear Heap Cache Playbook' executed successfully on US-East-01-L-03.",
        severity="Info"
    ))
    
    # Seed default notification logs
    print("Seeding default notifications...")
    db.add(NotificationLog(
        timestamp=now - timedelta(minutes=15),
        channel="App",
        subject="AI Engine: High Risk Alert",
        message="Anomalous GC deviation patterns detected in EU-West-02-N-02.",
        status="Unread"
    ))
    db.add(NotificationLog(
        timestamp=now - timedelta(minutes=2),
        channel="App",
        subject="Self-Healing Completed",
        message="Restart Container playbook executed successfully on US-East-01-L-03.",
        status="Unread"
    ))
    
    db.commit()
    db.close()
    print("Database seeding completed successfully.")

if __name__ == "__main__":
    seed_database()
