import unittest
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from machine_learning.trainer import load_model_assets, train_model
from machine_learning.explainability import explain_prediction
from backend.config import settings

class TestMachineLearningLayer(unittest.TestCase):
    def test_model_loading_and_fallback_training(self):
        # Trigger model load (automatically trains model if missing)
        model, scaler = load_model_assets()
        self.assertIsNotNone(model)
        self.assertIsNotNone(scaler)
        
        # Check model files exist
        self.assertTrue(os.path.exists(settings.MODEL_PATH))
        self.assertTrue(os.path.exists(settings.SCALER_PATH))

    def test_explain_prediction_weights(self):
        test_payload = {
            "heap_memory_growth_rate": 88.4,
            "gc_frequency_deviation": 12.4,
            "active_thread_count_overflow": 8402,
            "memory_swap_usage": 2.4,
            "cpu_usage": 82.0,
            "disk_write_latency": 5.8
        }
        explanation = explain_prediction(test_payload)
        
        # Validate keys matching UI expectations are present
        self.assertIn("heap_memory_growth_rate", explanation)
        self.assertIn("gc_frequency_deviation", explanation)
        
        # Each weight details must have float values
        weights = explanation["heap_memory_growth_rate"]
        self.assertIn("weight_pct", weights)
        self.assertIn("direction", weights)
        self.assertTrue(0 <= weights["weight_pct"] <= 100)

if __name__ == "__main__":
    unittest.main()
