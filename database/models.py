from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Index
from database.connection import Base

class Metric(Base):
    __tablename__ = "metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    resource_id = Column(String, nullable=False, index=True)
    metric_name = Column(String, nullable=False, index=True)  # cpu_usage, memory_usage, disk_latency, gc_frequency
    value = Column(Float, nullable=False)
    region = Column(String, nullable=False, index=True)       # us-east-01, eu-west-02, asia-south-03

    # Compound index for fast queries
    __table_args__ = (
        Index("idx_metric_resource_time", "resource_id", "timestamp"),
        Index("idx_metric_name_time", "metric_name", "timestamp"),
    )


class PredictionHistory(Base):
    __tablename__ = "prediction_history"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    alert_id = Column(String, nullable=False, unique=True, index=True) # e.g., #SENT-8842
    resource_id = Column(String, nullable=False, index=True)
    predicted_failure_time = Column(DateTime, nullable=False)
    probability = Column(Float, nullable=False)
    explanation_json = Column(Text, nullable=False)                    # SHAP local feature importances JSON
    status = Column(String, default="Active", nullable=False, index=True) # Active, Acknowledged, Resolved, Ignored


class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    severity = Column(String, nullable=False)                           # Critical, Warning, Info
    status = Column(String, default="Active", nullable=False, index=True) # Active, Acknowledged, Resolved, Silenced
    message = Column(String, nullable=False)
    resource_id = Column(String, nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


class SelfHealingLog(Base):
    __tablename__ = "self_healing_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    workflow_name = Column(String, nullable=False)                      # Restart Container, Clear Heap Cache, Scale Up
    target_resource = Column(String, nullable=False, index=True)        # Node ID, e.g., EU-West-N-02
    action_taken = Column(String, nullable=False)
    status = Column(String, nullable=False, index=True)                 # Success, Failed, In-Progress
    error_message = Column(Text, nullable=True)
    time_saved_minutes = Column(Integer, default=0)


class CarbonOptimization(Base):
    __tablename__ = "carbon_optimization"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    resource_id = Column(String, nullable=False, index=True)
    service_name = Column(String, nullable=False, index=True)
    wattage = Column(Float, nullable=False)
    intensity_g_kwh = Column(Float, nullable=False)                     # grid intensity (gCO2/kWh)
    carbon_impact_g_h = Column(Float, nullable=False)                   # carbon impact (gCO2/hour)
    efficiency_class = Column(String, nullable=False)                   # High, Medium, Low, Optimal


class SystemEvent(Base):
    __tablename__ = "system_events"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    event_type = Column(String, nullable=False, index=True)             # Scale-Up, Migration, Remediation, UserAction
    description = Column(String, nullable=False)
    severity = Column(String, default="Info", nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    action = Column(String, nullable=False)
    ip_address = Column(String, nullable=False)


class SystemSetting(Base):
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String, unique=True, nullable=False, index=True)
    value = Column(String, nullable=False)
    category = Column(String, default="General", nullable=False)
    description = Column(String, nullable=True)


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    category = Column(String, nullable=False)  # Bug, Feature, Support, Question
    subject = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    contact_email = Column(String, nullable=False)
    status = Column(String, default="Open", nullable=False, index=True)


class NotificationLog(Base):
    __tablename__ = "notification_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    channel = Column(String, nullable=False, index=True)  # App, Email, Slack, Teams, Webhook
    subject = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String, default="Sent", nullable=False)


class SystemTelemetry(Base):
    __tablename__ = "system_telemetry"
    
    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    hostname = Column(String, nullable=False)
    os_version = Column(String, nullable=False)
    boot_time = Column(Float, nullable=False)
    uptime = Column(Float, nullable=False)
    
    cpu_usage = Column(Float, nullable=False)
    cpu_cores = Column(Integer, nullable=False)
    cpu_frequency = Column(Float, nullable=True)
    
    ram_total = Column(Float, nullable=False)
    ram_used = Column(Float, nullable=False)
    ram_available = Column(Float, nullable=False)
    ram_percent = Column(Float, nullable=False)
    
    disk_total = Column(Float, nullable=False)
    disk_used = Column(Float, nullable=False)
    disk_free = Column(Float, nullable=False)
    disk_percent = Column(Float, nullable=False)
    
    disk_read_bytes = Column(Float, nullable=False)
    disk_write_bytes = Column(Float, nullable=False)
    
    net_bytes_sent = Column(Float, nullable=False)
    net_bytes_recv = Column(Float, nullable=False)
    net_upload_speed = Column(Float, nullable=False)
    net_download_speed = Column(Float, nullable=False)
    
    running_processes_count = Column(Integer, nullable=False)
    top_cpu_processes = Column(Text, nullable=False) # JSON list of dicts
    top_mem_processes = Column(Text, nullable=False) # JSON list of dicts

