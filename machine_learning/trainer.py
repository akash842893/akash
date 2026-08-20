import os
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, accuracy_score
from machine_learning.dataset_generator import generate_telemetry_dataset
from backend.config import logger, settings

FEATURE_NAMES = [
    "heap_memory_growth_rate",
    "gc_frequency_deviation",
    "active_thread_count_overflow",
    "memory_swap_usage",
    "cpu_usage",
    "disk_write_latency"
]

def train_model():
    """
    Loads dataset, trains a Random Forest anomaly detection model,
    saves the model assets, and evaluates performance.
    """
    dataset_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset", "training_data.csv")
    
    # Auto-generate dataset if not present
    if not os.path.exists(dataset_path):
        logger.info("Training dataset not found. Generating a new synthetic dataset...")
        generate_telemetry_dataset(dataset_path)
        
    df = pd.read_csv(dataset_path)
    X = df[FEATURE_NAMES]
    y = df["failure_target"]
    
    # Train-test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Standardize features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train Random Forest Classifier
    logger.info("Training Random Forest Classifier model...")
    model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    model.fit(X_train_scaled, y_train)
    
    # Evaluate
    predictions = model.predict(X_test_scaled)
    acc = accuracy_score(y_test, predictions)
    report = classification_report(y_test, predictions)
    
    logger.info(f"Model Training Completed. Accuracy: {acc:.4f}")
    logger.info(f"Classification Report:\n{report}")
    
    # Ensure serialization directories exist
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    
    # Persist model and scaler
    joblib.dump(model, settings.MODEL_PATH)
    joblib.dump(scaler, settings.SCALER_PATH)
    logger.info(f"Model persisted to {settings.MODEL_PATH}")
    logger.info(f"Scaler persisted to {settings.SCALER_PATH}")
    
    return model, scaler

def load_model_assets():
    """
    Helper function to load the serialized model and scaler.
    If they do not exist, triggers training automatically.
    """
    if not os.path.exists(settings.MODEL_PATH) or not os.path.exists(settings.SCALER_PATH):
        logger.warning("Serialized model or scaler not found. Triggering automated model training...")
        return train_model()
    
    model = joblib.load(settings.MODEL_PATH)
    scaler = joblib.load(settings.SCALER_PATH)
    return model, scaler

if __name__ == "__main__":
    train_model()
