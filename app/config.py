import os
from dotenv import load_dotenv
from app.db.config import DatabaseConfig

load_dotenv()

class AppConfig:
    def __init__(self):
        self.concurrent_workers: int = int(os.getenv("CONCURRENT_WORKERS", "5"))
        self.redis_host: str = os.getenv("REDIS_HOST", "redis")
        self.redis_port: int = int(os.getenv("REDIS_PORT", "6379"))
        
        self.db_config = DatabaseConfig()

app_config = AppConfig()
