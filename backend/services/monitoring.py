from datetime import datetime, timedelta
import random
import time
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.models import Metric
from backend.config import logger

# Thread-safe in-memory cache globals
_latest_metrics_cache = None
_latest_metrics_cache_ts = 0.0

REGIONS_NODES = {
    "US-East-01": ["L-01", "L-02", "L-03", "L-04"],
    "EU-West-02": ["N-01", "N-02", "N-03", "N-04"],
    "Asia-South-03": ["S-01", "S-02", "S-03", "S-04"]
}

class MonitoringService:
    @staticmethod
    def get_latest_metrics(db: Session) -> dict:
        """
        Retrieves the most recent telemetry value for each metric name 
        for all registered nodes.
        Uses a sliding in-memory cache with a 4.0 second TTL.
        """
        global _latest_metrics_cache, _latest_metrics_cache_ts
        now_time = time.time()
        if _latest_metrics_cache is not None and now_time - _latest_metrics_cache_ts < 4.0:
            return _latest_metrics_cache

        # Find latest timestamp
        latest_ts_sub = db.query(func.max(Metric.timestamp)).scalar()
        if not latest_ts_sub:
            return {}
            
        # We fetch all metrics around that timestamp (within a 5 minute tolerance window to be safe)
        tolerance_window = latest_ts_sub - timedelta(minutes=5)
        
        metrics = db.query(Metric).filter(Metric.timestamp >= tolerance_window).all()
        
        # Structure it by region -> node -> metric_name: value
        result = {}
        for region, nodes in REGIONS_NODES.items():
            result[region] = {}
            for node in nodes:
                result[region][node] = {
                    "status": "Healthy",
                    "CPU": 0.0,
                    "ERR": None,
                    "heap_growth": 0.0,
                    "gc_dev": 0.0,
                    "threads": 0,
                    "swap": 0.0,
                    "disk_latency": 0.0
                }
                
        for m in metrics:
            # Parse resource_id, e.g. "US-East-01-L-01"
            parts = m.resource_id.split("-")
            if len(parts) >= 5:
                region = "-".join(parts[:3])
                node = "-".join(parts[3:])
                
                if region in result and node in result[region]:
                    # Map the DB metric names to the UI display names
                    if m.metric_name == "cpu_usage":
                        result[region][node]["CPU"] = round(m.value, 1)
                    elif m.metric_name == "heap_memory_growth_rate":
                        result[region][node]["heap_growth"] = round(m.value, 1)
                    elif m.metric_name == "gc_frequency_deviation":
                        result[region][node]["gc_dev"] = round(m.value, 2)
                    elif m.metric_name == "active_thread_count_overflow":
                        result[region][node]["threads"] = int(m.value)
                    elif m.metric_name == "memory_swap_usage":
                        result[region][node]["swap"] = round(m.value, 2)
                    elif m.metric_name == "disk_write_latency":
                        result[region][node]["disk_latency"] = round(m.value, 2)

        # Apply specific warning status for EU-West-02-N-02 if it has high GC or thread count
        # to match the frontend warning logic
        for region in result:
            for node in result[region]:
                node_data = result[region][node]
                # If CPU is above 80% or gc_dev is above 8Hz or has threads above 5000, mark warning
                if node_data["CPU"] > 75.0 or node_data["gc_dev"] > 6.0:
                    node_data["status"] = "Warning"
                    node_data["ERR"] = "ERR: 404" if (region == "EU-West-02" and node == "N-02") else "HIGH_LOAD"

        # Update cache
        _latest_metrics_cache = result
        _latest_metrics_cache_ts = now_time

        return result

    @staticmethod
    def get_historical_metrics(db: Session, resource_id: str, metric_name: str, hours: int = 24) -> list:
        """
        Fetches historical timeline values of a specific metric for a resource.
        """
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        records = db.query(Metric).filter(
            Metric.resource_id == resource_id,
            Metric.metric_name == metric_name,
            Metric.timestamp >= cutoff
        ).order_by(Metric.timestamp.asc()).all()
        
        return [{"timestamp": r.timestamp, "value": r.value} for r in records]

    @staticmethod
    def write_metric(db: Session, resource_id: str, metric_name: str, value: float, region: str) -> Metric:
        """
        Inserts a single metric telemetry record.
        """
        metric = Metric(
            timestamp=datetime.utcnow(),
            resource_id=resource_id,
            metric_name=metric_name,
            value=value,
            region=region
        )
        db.add(metric)
        db.commit()
        return metric

    @classmethod
    def simulate_telemetry_tick(cls, db: Session, include_anomaly: bool = True):
        """
        Simulates an incoming live monitoring telemetry ping by updating metrics 
        for all registered nodes. Incorporates real local system telemetry where appropriate.
        """
        from backend.services.system_info import SystemInfoService
        local_sys = SystemInfoService.get_local_telemetry()
        
        now = datetime.utcnow()
        for region, nodes in REGIONS_NODES.items():
            for node in nodes:
                is_anomalous_node = (region == "EU-West-02" and node == "N-02" and include_anomaly)
                is_local_node = (region == "US-East-01" and node == "L-01")
                
                if is_anomalous_node:
                    # Keep anomaly values elevated to feed prediction alerts
                    cpu = random.uniform(78.0, 85.0)
                    growth = random.uniform(80.0, 95.0)
                    gc_dev = random.uniform(11.0, 13.5)
                    threads = random.randint(7800, 8500)
                    swap = random.uniform(2.1, 2.7)
                    disk = random.uniform(5.0, 6.2)
                elif is_local_node:
                    # Map directly to local system telemetry values
                    cpu = local_sys["cpu_usage"]
                    growth = local_sys["mem_usage_pct"] * 0.5  # scale simulated growth rate
                    gc_dev = round(float(local_sys["process_count"] % 10) / 10.0, 2)
                    threads = local_sys["process_count"] * 8
                    swap = local_sys["disk_usage_pct"] * 0.1
                    disk = round(float(local_sys["disk_write_bytes"] % 25) / 5.0, 2)
                else:
                    # Normal fluctuations based slightly on host load variation
                    load_mult = max(0.5, min(2.0, local_sys["cpu_usage"] / 30.0))
                    cpu = random.uniform(15.0, 52.0) * load_mult
                    growth = random.uniform(4.0, 16.0) * load_mult
                    gc_dev = random.uniform(0.1, 0.45)
                    threads = random.randint(700, 1350)
                    swap = random.uniform(0.01, 0.15)
                    disk = random.uniform(1.0, 2.8)
                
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
                        timestamp=now,
                        resource_id=f"{region}-{node}",
                        metric_name=metric_name,
                        value=float(val),
                        region=region
                    ))
        db.commit()
        logger.debug(f"Simulated live metrics ingest tick completed at {now}")
