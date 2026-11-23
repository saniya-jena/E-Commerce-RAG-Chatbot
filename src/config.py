from pydantic_settings import BaseSettings
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = PROJECT_ROOT / "data" / "processed"
DEFAULT_PRODUCT_DATA_PATH = PROCESSED_DATA_DIR / "processed_products.csv" if (PROCESSED_DATA_DIR / "processed_products.csv").exists() else RAW_DATA_DIR / "product_information_dataset.csv"
DEFAULT_ORDER_DATA_PATH = PROCESSED_DATA_DIR / "processed_orders.csv" if (PROCESSED_DATA_DIR / "processed_orders.csv").exists() else RAW_DATA_DIR / "order_data_dataset.csv"

class Settings(BaseSettings):
    """Application settings"""

    # API Settings
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    API_BASE_URL: str = "http://localhost:8000"

    # Data Paths
    DATA_DIR: Path = PROJECT_ROOT / "data"
    RAW_DATA_DIR: Path = PROJECT_ROOT / "data" / "raw"
    PROCESSED_DATA_DIR: Path = PROJECT_ROOT / "data" / "processed"

    # Use processed data if available, otherwise use raw data
    PRODUCT_DATA_PATH: Path = DEFAULT_PRODUCT_DATA_PATH
    ORDER_DATA_PATH: Path = DEFAULT_ORDER_DATA_PATH
    EMBEDDING_CACHE_PATH: Path = PROJECT_ROOT / "data" / "processed" / "semantic_embeddings.npz"

    # Model Settings
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    ORDER_ACCESS_TOKEN: str = ""
    SESSION_SECRET: str = ""
    OLLAMA_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen3:1.7b"
    OLLAMA_TIMEOUT_SECONDS: int = 60
    
    CORS_ORIGINS: str = "http://localhost:5173"

    # Development Settings
    DEBUG: bool = True
    RELOAD: bool = True

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}
