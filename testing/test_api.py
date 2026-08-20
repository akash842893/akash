import unittest
import os
import sys
from fastapi.testclient import TestClient

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.main import app

class TestRESTApiLayer(unittest.TestCase):
    def setUp(self):
        from backend.services.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: {"username": "test_admin", "role": "admin"}
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()

    def test_health_check(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "healthy")
        self.assertIn("sqlite_database", data["components"])

    def test_pages_routing(self):
        # Serve executive dashboard
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Cloud Sentinel | Executive Dashboard", res.text)
        
        # Serve workflows
        res = self.client.get("/workflows")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Self-Healing &amp; Workflow Automation", res.text)

        # Serve AI Insights
        res = self.client.get("/ai-insights")
        self.assertEqual(res.status_code, 200)
        self.assertIn("XAI Insights | Cloud Sentinel", res.text)

        # Serve Sustainability
        res = self.client.get("/sustainability")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Sustainability &amp; Carbon Optimization", res.text)

        # Serve Infrastructure Monitoring
        res = self.client.get("/monitoring")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Live Infrastructure Monitoring", res.text)

    def test_dashboard_api(self):
        res = self.client.get("/api/v1/dashboard/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("health_score", data)
        self.assertIn("uptime", data)

    def test_metrics_latest_matrix(self):
        res = self.client.get("/api/v1/metrics/latest")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        # Should have regional groups
        self.assertIn("US-East-01", data)
        self.assertIn("EU-West-02", data)

    def test_predictions_api(self):
        test_payload = {
            "resource_id": "EU-West-02-N-02",
            "heap_memory_growth_rate": 88.4,
            "gc_frequency_deviation": 12.4,
            "active_thread_count_overflow": 8402,
            "memory_swap_usage": 2.4,
            "cpu_usage": 82.0,
            "disk_write_latency": 5.8
        }
        res = self.client.post("/api/v1/predict-failure", json=test_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("is_anomaly", data)
        self.assertTrue(data["is_anomaly"]) # Since parameters denote high leak load
        self.assertIn("explanation", data)

    def test_self_healing_api(self):
        payload = {
            "workflow_name": "Restart Container Playbook",
            "target_resource": "EU-West-02-N-02"
        }
        res = self.client.post("/api/v1/self-heal", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "Success")
        self.assertEqual(data["workflow"], "Restart Container Playbook")

    def test_carbon_aware_api(self):
        payload = {
            "action_name": "Queue Transition"
        }
        res = self.client.post("/api/v1/carbon/action", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "Success")

    def test_alerts_feed(self):
        res = self.client.get("/alerts")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(isinstance(res.json(), list))

    def test_report_compilation(self):
        res = self.client.get("/reports")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("report_id", data)
        self.assertIn("operational_summary", data)

    def test_settings_endpoints(self):
        # 1. Get settings
        res = self.client.get("/api/v1/settings")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("Monitoring", data)
        
        # 2. Update settings
        payload = {
            "settings": {
                "theme": "dark",
                "auto_refresh": "true"
            }
        }
        res = self.client.post("/api/v1/settings", json=payload)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "Success")

    def test_support_endpoints(self):
        # 1. Create support ticket
        ticket = {
            "category": "Bug",
            "subject": "Heap Overflow Alert latency",
            "description": "Auto-remediation playbooks are lagging on heap overflow...",
            "contact_email": "akashdsaiml@gmail.com"
        }
        res = self.client.post("/api/v1/support/ticket", json=ticket)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "Success")
        
        # 2. List support tickets (admin role checker)
        res = self.client.get("/api/v1/support/tickets")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(len(res.json()) > 0)

    def test_report_export_endpoints(self):
        # 1. Export JSON
        res = self.client.get("/reports/export?format=json")
        self.assertEqual(res.status_code, 200)
        self.assertIn("report_id", res.json())
        
        # 2. Export CSV
        res = self.client.get("/reports/export?format=csv")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Category,Metric Name,Metric Value", res.text)
        
        # 3. Export PDF
        res = self.client.get("/reports/export?format=pdf")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"%PDF-1.4", res.content)

    def test_additional_html_pages(self):
        # Serve settings.html
        res = self.client.get("/settings")
        self.assertEqual(res.status_code, 200)
        self.assertIn("System Settings", res.text)

        # Serve support.html
        res = self.client.get("/support")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Support Center", res.text)

        # Serve reports.html
        res = self.client.get("/reports-page")
        self.assertEqual(res.status_code, 200)
        self.assertIn("Operational Reports", res.text)

    def test_notification_and_alert_override_endpoints(self):
        # Explicitly seed test notification log
        from database.connection import SessionLocal
        from database.models import NotificationLog
        from datetime import datetime
        db = SessionLocal()
        db.query(NotificationLog).delete()
        db.add(NotificationLog(
            timestamp=datetime.utcnow(),
            channel="App",
            subject="Test Notification Alert",
            message="Test details check.",
            status="Unread"
        ))
        db.commit()
        db.close()

        # 1. Get notifications
        res = self.client.get("/api/v1/notifications")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(len(res.json()) > 0)
        first_notif = res.json()[0]
        
        # 2. Mark notification as read
        res = self.client.post(f"/api/v1/notifications/{first_notif['id']}/read")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "Success")
        
        # 3. Silence active alert
        res = self.client.post("/alerts/PREDICTION-8842-X/silence")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "Success")
        
        # 4. Acknowledge active alert
        res = self.client.post("/alerts/PREDICTION-8842-X/acknowledge")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "Success")
        
        # 5. Clear all notifications
        res = self.client.post("/api/v1/notifications/clear")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["status"], "Success")

    def test_login_flow(self):
        # Invalid login
        res = self.client.post("/login", data={"username": "wrong", "password": "wrong"})
        self.assertEqual(res.status_code, 401)
        
        # Valid Admin login
        res = self.client.post("/login", data={"username": "admin", "password": "admin123"})
        self.assertEqual(res.status_code, 200)
        self.assertIn("access_token", res.headers.get("set-cookie", ""))
        
        # Valid Viewer login
        res = self.client.post("/login", data={"username": "viewer", "password": "viewer123"})
        self.assertEqual(res.status_code, 200)
        self.assertIn("access_token", res.headers.get("set-cookie", ""))

    def test_system_telemetry_endpoints(self):
        # Seed a telemetry row first to ensure DB queries work
        from database.connection import SessionLocal, engine, Base
        from database.models import SystemTelemetry
        from datetime import datetime
        import json
        
        # Ensure database tables exist in test sqlite file
        Base.metadata.create_all(bind=engine)
        
        db = SessionLocal()
        # Clean any old rows to make it deterministic
        db.query(SystemTelemetry).delete()
        
        record = SystemTelemetry(
            timestamp=datetime.utcnow(),
            hostname="test-laptop",
            os_version="Windows 11 Test",
            boot_time=1700000000.0,
            uptime=3600.0,
            cpu_usage=12.5,
            cpu_cores=8,
            cpu_frequency=3200.0,
            ram_total=16.0 * 1024 * 1024 * 1024,
            ram_used=8.0 * 1024 * 1024 * 1024,
            ram_available=8.0 * 1024 * 1024 * 1024,
            ram_percent=50.0,
            disk_total=500.0 * 1024 * 1024 * 1024,
            disk_used=250.0 * 1024 * 1024 * 1024,
            disk_free=250.0 * 1024 * 1024 * 1024,
            disk_percent=50.0,
            disk_read_bytes=1000000.0,
            disk_write_bytes=2000000.0,
            net_bytes_sent=500000.0,
            net_bytes_recv=1500000.0,
            net_upload_speed=1.5,
            net_download_speed=4.5,
            running_processes_count=120,
            top_cpu_processes=json.dumps([{"pid": 123, "name": "python", "cpu_percent": 5.0, "memory_percent": 1.2}]),
            top_mem_processes=json.dumps([{"pid": 123, "name": "python", "cpu_percent": 5.0, "memory_percent": 1.2}])
        )
        db.add(record)
        db.commit()
        db.close()
        
        # Test GET /api/v1/system/latest
        res = self.client.get("/api/v1/system/latest")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["hostname"], "test-laptop")
        self.assertEqual(data["cpu"]["cores"], 8)
        
        # Test GET /api/v1/system/history
        res = self.client.get("/api/v1/system/history")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(len(res.json()) > 0)
        
        # Test GET /api/v1/system/processes
        res = self.client.get("/api/v1/system/processes")
        self.assertEqual(res.status_code, 200)
        proc_data = res.json()
        self.assertEqual(proc_data["running_processes_count"], 120)
        self.assertTrue(len(proc_data["top_cpu_consuming"]) > 0)
        
        # Test GET /api/v1/system/network
        res = self.client.get("/api/v1/system/network")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()[0]["upload_speed_mbps"], 1.5)
        
        # Test GET /api/v1/system/disk
        res = self.client.get("/api/v1/system/disk")
        self.assertEqual(res.status_code, 200)
        
        # Test GET /api/v1/system/memory
        res = self.client.get("/api/v1/system/memory")
        self.assertEqual(res.status_code, 200)
        
        # Test GET /api/v1/system/cpu
        res = self.client.get("/api/v1/system/cpu")
        self.assertEqual(res.status_code, 200)

if __name__ == "__main__":
    unittest.main()
