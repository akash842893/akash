import asyncio
import os
import random
import json
from datetime import datetime, timedelta
import joblib
import pandas as pd
from database.connection import SessionLocal
from database.models import Metric, PredictionHistory, Alert, CarbonOptimization, SelfHealingLog, SystemEvent
from backend.services.system_info import SystemInfoService
from backend.services.monitoring import REGIONS_NODES
from machine_learning.explainability import explain_prediction
from backend.config import logger

# Module-level dictionary to persist previous node states for gradual drifting (random walks)
_node_states = {}

async def telemetry_simulator_loop(state):
    """
    Unified periodic background task that:
    1. Collects real local system telemetry for host node L-01.
    2. Runs a stateful gradual random walk telemetry simulation (interval: 5s) for all other cloud nodes.
    3. Handles anomaly state drifting (spikes) and recovery events for EU-West-02-N-02.
    4. Evaluates ML prediction classification and alert logging.
    5. Updates carbon optimization metrics and self-healing KPIs.
    """
    logger.info("Scheduler: Consolidated Telemetry Simulator started (5s interval)")
    model_path = "machine_learning/models/anomaly_detector.joblib"
    scaler_path = "machine_learning/models/scaler.joblib"
    
    global _node_states
    
    while state.get("running", True):
        try:
            db = SessionLocal()
            now = datetime.utcnow()
            
            # Read local host info
            local_sys = SystemInfoService.get_local_telemetry()
            
            # Initialize states if empty
            if not _node_states:
                for region, nodes in REGIONS_NODES.items():
                    for node in nodes:
                        key = f"{region}-{node}"
                        _node_states[key] = {
                            "cpu_usage": 35.0,
                            "memory_usage": 45.0,
                            "disk_usage": 40.0,
                            "network_usage": 25.0,
                            "heap_memory_growth_rate": 12.0,
                            "gc_frequency_deviation": 0.3,
                            "active_thread_count_overflow": 1000,
                            "memory_swap_usage": 0.05,
                            "disk_write_latency": 1.8,
                            "disk_read_speed": 45.0,
                            "disk_write_speed": 22.0,
                            "incident_state": "normal"
                        }
            
            # Update each node
            for region, nodes in REGIONS_NODES.items():
                for node in nodes:
                    key = f"{region}-{node}"
                    is_local = (region == "US-East-01" and node == "L-01")
                    is_anomaly_target = (region == "EU-West-02" and node == "N-02")
                    
                    ns = _node_states[key]
                    
                    if is_local:
                        # Local System Ingestion
                        ns["cpu_usage"] = local_sys["cpu_usage"]
                        ns["memory_usage"] = local_sys["mem_usage_pct"]
                        ns["disk_usage"] = local_sys["disk_usage_pct"]
                        ns["network_usage"] = float((local_sys["net_sent_bytes"] + local_sys["net_recv_bytes"]) % 1000000) / 125000.0  # Mbps
                        ns["heap_memory_growth_rate"] = local_sys["mem_usage_pct"] * 0.4
                        ns["gc_frequency_deviation"] = round(float(local_sys["process_count"] % 10) / 10.0, 2)
                        ns["active_thread_count_overflow"] = local_sys["process_count"] * 8
                        ns["memory_swap_usage"] = local_sys["disk_usage_pct"] * 0.1
                        ns["disk_write_latency"] = round(float(local_sys["disk_write_bytes"] % 25) / 5.0, 2)
                        ns["disk_read_speed"] = round(float(local_sys["disk_read_bytes"] % 5000000) / 1000000.0, 1)
                        ns["disk_write_speed"] = round(float(local_sys["disk_write_bytes"] % 2000000) / 1000000.0, 1)
                    elif is_anomaly_target:
                        # Anomaly target logic
                        # Check if SRE acknowledged/resolved alert
                        active_alert = db.query(Alert).filter(
                            Alert.resource_id == "EU-West-02-N-02",
                            Alert.status == "Active"
                        ).first()
                        
                        if not active_alert:
                            if ns["incident_state"] == "spiking":
                                # Approved resolution has happened, return to normal
                                ns["incident_state"] = "normal"
                                ns["cpu_usage"] = random.uniform(22.0, 35.0)
                                ns["memory_usage"] = random.uniform(35.0, 48.0)
                                ns["heap_memory_growth_rate"] = random.uniform(8.0, 15.0)
                                ns["gc_frequency_deviation"] = random.uniform(0.1, 0.45)
                                ns["active_thread_count_overflow"] = random.randint(800, 1200)
                                ns["memory_swap_usage"] = random.uniform(0.01, 0.1)
                                ns["disk_write_latency"] = random.uniform(1.0, 2.5)
                            else:
                                # Normal drift
                                # 5% chance to start a new memory leak spike incident
                                if random.random() < 0.05:
                                    ns["incident_state"] = "spiking"
                                    logger.warning("Scheduler: Initiating memory leak load spike on node EU-West-02-N-02")
                                    # Log event
                                    db.add(SystemEvent(
                                        timestamp=now,
                                        event_type="AnomalyDriftStarted",
                                        description="Node EU-West-02-N-02 JVM heap utilization starting to drift anomalously.",
                                        severity="Warning"
                                    ))
                                else:
                                    # Normal drift
                                    ns["cpu_usage"] = max(20.0, min(75.0, ns["cpu_usage"] + random.uniform(-2.0, 2.0)))
                                    ns["memory_usage"] = max(30.0, min(75.0, ns["memory_usage"] + random.uniform(-1.5, 1.5)))
                                    ns["disk_usage"] = max(20.0, min(80.0, ns["disk_usage"] + random.uniform(-0.2, 0.2)))
                                    ns["network_usage"] = max(10.0, min(65.0, ns["network_usage"] + random.uniform(-3.0, 3.0)))
                                    ns["heap_memory_growth_rate"] = max(4.0, min(25.0, ns["heap_memory_growth_rate"] + random.uniform(-1.0, 1.0)))
                                    ns["gc_frequency_deviation"] = max(0.1, min(1.5, ns["gc_frequency_deviation"] + random.uniform(-0.1, 0.1)))
                                    ns["active_thread_count_overflow"] = max(500, min(2000, ns["active_thread_count_overflow"] + random.randint(-80, 80)))
                                    ns["memory_swap_usage"] = max(0.01, min(0.3, ns["memory_swap_usage"] + random.uniform(-0.02, 0.02)))
                                    ns["disk_write_latency"] = max(1.0, min(3.0, ns["disk_write_latency"] + random.uniform(-0.15, 0.15)))
                        
                        if ns["incident_state"] == "spiking":
                            # Gradual upward load spike
                            ns["cpu_usage"] = min(95.0, ns["cpu_usage"] + random.uniform(2.5, 4.5))
                            ns["memory_usage"] = min(90.0, ns["memory_usage"] + random.uniform(2.0, 4.0))
                            ns["disk_usage"] = min(85.0, ns["disk_usage"] + random.uniform(0.1, 0.3))
                            ns["network_usage"] = min(80.0, ns["network_usage"] + random.uniform(1.5, 3.5))
                            ns["heap_memory_growth_rate"] = min(95.0, ns["heap_memory_growth_rate"] + random.uniform(5.0, 10.0))
                            ns["gc_frequency_deviation"] = min(13.5, ns["gc_frequency_deviation"] + random.uniform(0.8, 1.8))
                            ns["active_thread_count_overflow"] = min(8500, ns["active_thread_count_overflow"] + random.randint(400, 700))
                            ns["memory_swap_usage"] = min(2.8, ns["memory_swap_usage"] + random.uniform(0.1, 0.25))
                            ns["disk_write_latency"] = min(6.5, ns["disk_write_latency"] + random.uniform(0.25, 0.55))
                    else:
                        # Normal nodes standard random walk
                        ns["cpu_usage"] = max(20.0, min(70.0, ns["cpu_usage"] + random.uniform(-2.5, 2.5)))
                        ns["memory_usage"] = max(30.0, min(80.0, ns["memory_usage"] + random.uniform(-2.0, 2.0)))
                        ns["disk_usage"] = max(20.0, min(85.0, ns["disk_usage"] + random.uniform(-0.3, 0.3)))
                        ns["network_usage"] = max(10.0, min(80.0, ns["network_usage"] + random.uniform(-4.0, 4.0)))
                        ns["heap_memory_growth_rate"] = max(4.0, min(25.0, ns["heap_memory_growth_rate"] + random.uniform(-1.2, 1.2)))
                        ns["gc_frequency_deviation"] = max(0.1, min(1.2, ns["gc_frequency_deviation"] + random.uniform(-0.08, 0.08)))
                        ns["active_thread_count_overflow"] = max(500, min(2200, ns["active_thread_count_overflow"] + random.randint(-100, 100)))
                        ns["memory_swap_usage"] = max(0.01, min(0.25, ns["memory_swap_usage"] + random.uniform(-0.01, 0.01)))
                        ns["disk_write_latency"] = max(1.0, min(3.5, ns["disk_write_latency"] + random.uniform(-0.2, 0.2)))
                        ns["disk_read_speed"] = max(10.0, min(120.0, ns["disk_read_speed"] + random.uniform(-4.0, 4.0)))
                        ns["disk_write_speed"] = max(5.0, min(60.0, ns["disk_write_speed"] + random.uniform(-2.5, 2.5)))
                    
                    # Store all metrics in the database Metrics table
                    for metric_name in [
                        "cpu_usage", "memory_usage", "disk_usage", "network_usage",
                        "heap_memory_growth_rate", "gc_frequency_deviation",
                        "active_thread_count_overflow", "memory_swap_usage",
                        "disk_write_latency", "disk_read_speed", "disk_write_speed"
                    ]:
                        val = ns.get(metric_name, 0.0)
                        db.add(Metric(
                            timestamp=now,
                            resource_id=f"{region}-{node}",
                            metric_name=metric_name,
                            value=float(val),
                            region=region
                        ))
            
            db.commit()
            
            # 2. Predictive Alert Engine Evaluation
            if os.path.exists(model_path) and os.path.exists(scaler_path):
                model = joblib.load(model_path)
                scaler = joblib.load(scaler_path)
                
                # Fetch latest values for EU-West-02-N-02
                latest_vals = {}
                features = ["cpu_usage", "heap_memory_growth_rate", "gc_frequency_deviation", "active_thread_count_overflow", "memory_swap_usage", "disk_write_latency"]
                for f in features:
                    val_rec = db.query(Metric.value).filter(
                        Metric.resource_id == "EU-West-02-N-02",
                        Metric.metric_name == f
                    ).order_by(Metric.timestamp.desc()).first()
                    latest_vals[f] = val_rec[0] if val_rec else 0.0
                
                # Run classification
                features_order = [
                    "heap_memory_growth_rate",
                    "gc_frequency_deviation",
                    "active_thread_count_overflow",
                    "memory_swap_usage",
                    "cpu_usage",
                    "disk_write_latency"
                ]
                features_df = pd.DataFrame([latest_vals])[features_order]
                scaled = scaler.transform(features_df)
                prob = float(model.predict_proba(scaled)[0][1])
                
                active_alert = db.query(Alert).filter(
                    Alert.resource_id == "EU-West-02-N-02",
                    Alert.status == "Active"
                ).first()
                
                if prob >= 0.85 and not active_alert:
                    alert_id = f"#SENT-{random.randint(1000, 9999)}"
                    msg = "Predicted memory leak in 45m. Node EU-West-02-N-02 is experiencing severe GC thrashing."
                    db.add(Alert(
                        severity="Critical",
                        status="Active",
                        message=msg,
                        resource_id="EU-West-02-N-02",
                        created_at=now
                    ))
                    
                    explanation = explain_prediction(latest_vals, model, scaler)
                    db.add(PredictionHistory(
                        timestamp=now,
                        alert_id=alert_id,
                        resource_id="EU-West-02-N-02",
                        predicted_failure_time=now + timedelta(minutes=45),
                        probability=prob,
                        explanation_json=json.dumps(explanation),
                        status="Active"
                    ))
                    db.add(SystemEvent(
                        timestamp=now,
                        event_type="AnomalyDetected",
                        description=f"AI Alert {alert_id} generated for EU-West-02-N-02: {msg}",
                        severity="Critical"
                    ))
                    logger.warning(f"Predictive Alert triggered for EU-West-02-N-02 (Confidence: {prob*100:.1f}%)")
                    db.commit()
            
            # 3. Fluctuate Carbon intensities slightly
            records = db.query(CarbonOptimization).all()
            for r in records:
                flux = random.uniform(-10.0, 10.0)
                new_intensity = max(10.0, r.intensity_g_kwh + flux)
                new_impact = (r.wattage * new_intensity) / 1000.0
                r.intensity_g_kwh = round(new_intensity, 1)
                r.carbon_impact_g_h = round(new_impact, 2)
                r.timestamp = now
            db.commit()
            db.close()
        except Exception as e:
            logger.error(f"Telemetry Simulator execution error: {str(e)}")
        await asyncio.sleep(5)
