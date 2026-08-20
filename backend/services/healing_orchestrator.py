from datetime import datetime, timedelta
import random
from sqlalchemy.orm import Session
from database.models import SelfHealingLog, PredictionHistory, Alert, SystemEvent, Metric
from backend.config import logger

class HealingOrchestratorService:
    @staticmethod
    def get_playbooks() -> list:
        """
        Returns a list of active playbooks matching the UI components.
        """
        return [
            {
                "id": "playbook-01",
                "name": "Restart Container Playbook",
                "triggers": ["Memory Leak", "GC Frequency Deviation"],
                "last_run": "2 hours ago",
                "status": "Active"
            },
            {
                "id": "playbook-02",
                "name": "Clear Heap Cache Playbook",
                "triggers": ["Java Heap Alert", "CPU Spike"],
                "last_run": "5 mins ago",
                "status": "Active"
            },
            {
                "id": "playbook-03",
                "name": "Scale Up Resource Pool",
                "triggers": ["CPU > 85%", "Storage > 90%"],
                "last_run": "1 day ago",
                "status": "Active"
            }
        ]

    @staticmethod
    def get_remediation_history(db: Session) -> list:
        """
        Retrieves a list of recent remediation actions from the database.
        """
        logs = db.query(SelfHealingLog).order_by(SelfHealingLog.timestamp.desc()).all()
        result = []
        for log in logs:
            result.append({
                "id": log.id,
                "timestamp": log.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "event_type": log.workflow_name,
                "target": log.target_resource,
                "action": log.action_taken,
                "status": log.status,
                "time_saved": f"{log.time_saved_minutes}m",
                "confidence": "94%" if log.time_saved_minutes == 45 else "88%"
            })
        return result

    @staticmethod
    def get_healing_summary(db: Session) -> dict:
        """
        Calculates aggregate self-healing statistics dynamically from DB records.
        """
        from sqlalchemy import func
        total_runs = db.query(SelfHealingLog).count()
        success_runs = db.query(SelfHealingLog).filter(SelfHealingLog.status == "Success").count()
        failed_runs = total_runs - success_runs
        
        success_pct = round((success_runs / total_runs) * 100) if total_runs > 0 else 100
        failed_pct = 100 - success_pct
        
        sum_minutes = db.query(func.sum(SelfHealingLog.time_saved_minutes)).scalar() or 0
        hours_saved = round(sum_minutes / 60.0, 1)
        
        # MTTR reduction formula: Base 35% + 0.5% per successful autonomous restart up to 75% limit
        mttr_reduction = min(75.0, 35.0 + success_runs * 0.5)
        
        return {
            "total_runs": total_runs,
            "success_runs": success_runs,
            "failed_runs": failed_runs,
            "success_pct": success_pct,
            "failed_pct": failed_pct,
            "hours_saved": hours_saved,
            "mttr_reduction": mttr_reduction
        }

    @staticmethod
    def execute_healing(db: Session, workflow_name: str, target_resource: str) -> dict:
        """
        Executes a simulated healing action:
        1. Logs the execution to SelfHealingLogs.
        2. Adds a SystemEvent.
        3. Marks corresponding Alerts and Predictions as 'Resolved'.
        4. Resets the target resource telemetry values in the database back to normal!
        """
        logger.info(f"Executing self-healing runbook '{workflow_name}' on resource {target_resource}...")
        
        # Determine healing properties
        if "Restart Container" in workflow_name:
            action_taken = "Container restarted successfully. Docker state re-initialized, JVM heap allocations purged."
            time_saved = 45
            status = "Success"
        elif "Clear Heap Cache" in workflow_name:
            action_taken = "JVM Garbage Collection garbage collection cycle forced. Garbage collection complete, heap reclaimed."
            time_saved = 12
            status = "Success"
        else:
            action_taken = f"Auto-remediation execution script completed for workflow '{workflow_name}'."
            time_saved = 20
            status = "Success"
            
        # 1. Log action in DB
        log_entry = SelfHealingLog(
            timestamp=datetime.utcnow(),
            workflow_name=workflow_name,
            target_resource=target_resource,
            action_taken=action_taken,
            status=status,
            time_saved_minutes=time_saved
        )
        db.add(log_entry)
        
        # 2. Add System Event
        db.add(SystemEvent(
            timestamp=datetime.utcnow(),
            event_type="Remediation",
            description=f"Self-healing runbook '{workflow_name}' executed on {target_resource}. Status: {status}.",
            severity="Info"
        ))
        
        # 3. Resolve active alerts & prediction histories for this target resource
        # Find matching predictions
        predictions = db.query(PredictionHistory).filter(
            PredictionHistory.resource_id == target_resource,
            PredictionHistory.status == "Active"
        ).all()
        for p in predictions:
            p.status = "Resolved"
            
        alerts = db.query(Alert).filter(
            Alert.resource_id == target_resource,
            Alert.status == "Active"
        ).all()
        for a in alerts:
            a.status = "Resolved"
            
        # 4. RESET TELEMETRY: Write a set of normal metrics to clear the warning/anomaly state!
        now = datetime.utcnow()
        # Parse region and node from target_resource, e.g. "EU-West-02-N-02"
        parts = target_resource.split("-")
        if len(parts) >= 5:
            region = "-".join(parts[:3])
        elif len(parts) >= 3:
            region = f"{parts[0]}-{parts[1]}"
        else:
            region = "EU-West-02" # Fallback
            
        reset_metrics = {
            "cpu_usage": random.uniform(22.0, 38.0),
            "heap_memory_growth_rate": random.uniform(8.0, 14.5),
            "gc_frequency_deviation": random.uniform(0.1, 0.4),
            "active_thread_count_overflow": random.randint(700, 1200),
            "memory_swap_usage": random.uniform(0.01, 0.05),
            "disk_write_latency": random.uniform(1.1, 2.2)
        }
        
        for name, val in reset_metrics.items():
            db.add(Metric(
                timestamp=now,
                resource_id=target_resource,
                metric_name=name,
                value=float(val),
                region=region
            ))
            
        db.commit()
        logger.info(f"Self-healing runbook completed. Target resource telemetry reset to normal levels.")
        
        return {
            "status": "Success",
            "workflow": workflow_name,
            "target": target_resource,
            "action": action_taken,
            "time_saved": f"{time_saved}m"
        }
