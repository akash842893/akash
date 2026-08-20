import os
import logging
from pydantic_settings import BaseSettings

# Define base paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "cloud_sentinel.db")

class Settings(BaseSettings):
    APP_NAME: str = "Cloud Sentinel Optimization Framework"
    DEBUG: bool = True
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "cloud-sentinel-default-key-please-change-in-production"
    
    # Database
    DATABASE_URL: str = f"sqlite:///{DB_PATH}"
    
    # CORS Origins
    CORS_ORIGINS: str = "*"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = os.path.join(BASE_DIR, "logs", "app.log")
    
    # ML model path
    MODEL_DIR: str = os.path.join(BASE_DIR, "machine_learning", "models")
    MODEL_PATH: str = os.path.join(MODEL_DIR, "anomaly_detector.joblib")
    SCALER_PATH: str = os.path.join(MODEL_DIR, "scaler.joblib")
    
    # Template configurations
    TEMPLATES_DIR: str = os.path.join(BASE_DIR, "frontend", "templates")
    ASSETS_DIR: str = os.path.join(BASE_DIR, "frontend", "assets")

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()

# Ensure necessary directories exist
os.makedirs(os.path.dirname(settings.LOG_FILE), exist_ok=True)
os.makedirs(settings.MODEL_DIR, exist_ok=True)
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(settings.LOG_FILE)
    ]
)
logger = logging.getLogger("cloud_sentinel")
logger.info(f"Loaded application configurations. Database target: {settings.DATABASE_URL}")
