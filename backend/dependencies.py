from typing import Generator
import os
import joblib
from database.connection import SessionLocal
from backend.config import settings

# Global cached assets
_model = None
_scaler = None

def get_db() -> Generator:
    """
    Dependency to get a database session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_ml_model() -> tuple:
    """
    FastAPI dependency injection to retrieve the cached ML model and scaler.
    """
    global _model, _scaler
    if _model is None or _scaler is None:
        if os.path.exists(settings.MODEL_PATH) and os.path.exists(settings.SCALER_PATH):
            _model = joblib.load(settings.MODEL_PATH)
            _scaler = joblib.load(settings.SCALER_PATH)
        else:
            # Fallback to automated trainer loading
            from machine_learning.trainer import load_model_assets
            _model, _scaler = load_model_assets()
    return _model, _scaler
