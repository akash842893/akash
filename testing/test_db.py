import unittest
import os
import sys

# Add root folder to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.connection import SessionLocal, engine, Base
from database.models import Metric, Alert, SelfHealingLog, CarbonOptimization

class TestDatabaseLayer(unittest.TestCase):
    def setUp(self):
        # Create schema if not exists
        Base.metadata.create_all(bind=engine)
        self.db = SessionLocal()

    def tearDown(self):
        self.db.close()

    def test_database_connection(self):
        # Can execute queries
        res = self.db.execute(Metric.__table__.select().limit(1)).all()
        self.assertIsNotNone(res)

    def test_metrics_insert_and_query(self):
        metric = Metric(
            resource_id="TEST-NODE-99",
            metric_name="cpu_usage",
            value=88.5,
            region="US-East-01"
        )
        self.db.add(metric)
        self.db.commit()
        
        # Query it back
        queried = self.db.query(Metric).filter(Metric.resource_id == "TEST-NODE-99").first()
        self.assertIsNotNone(queried)
        self.assertEqual(queried.value, 88.5)
        self.assertEqual(queried.region, "US-East-01")
        
        # Cleanup
        self.db.delete(queried)
        self.db.commit()

    def test_alerts_schema(self):
        alert = Alert(
            severity="Warning",
            status="Active",
            message="Test warning alert logic",
            resource_id="TEST-NODE-99"
        )
        self.db.add(alert)
        self.db.commit()
        
        queried = self.db.query(Alert).filter(Alert.resource_id == "TEST-NODE-99").first()
        self.assertIsNotNone(queried)
        self.assertEqual(queried.severity, "Warning")
        self.assertEqual(queried.status, "Active")
        
        self.db.delete(queried)
        self.db.commit()

    def test_self_healing_schema(self):
        log = SelfHealingLog(
            workflow_name="Clear Heap Cache Playbook",
            target_resource="TEST-NODE-99",
            action_taken="Reclaimed unreferenced heap items",
            status="Success",
            time_saved_minutes=12
        )
        self.db.add(log)
        self.db.commit()
        
        queried = self.db.query(SelfHealingLog).filter(SelfHealingLog.target_resource == "TEST-NODE-99").first()
        self.assertIsNotNone(queried)
        self.assertEqual(queried.time_saved_minutes, 12)
        
        self.db.delete(queried)
        self.db.commit()

if __name__ == "__main__":
    unittest.main()
