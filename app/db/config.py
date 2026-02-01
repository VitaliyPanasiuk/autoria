import os


class DatabaseConfig:
    def __init__(self):
        self.dump_time: str = os.getenv("DUMP_TIME", "12:00")
        self.scraper_start_time: str = os.getenv("SCRAPER_START_TIME", "12:00")
        
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            if database_url.startswith("postgresql://"):
                self._database_url = database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
            elif database_url.startswith("postgresql+asyncpg://"):
                self._database_url = database_url
            else:
                self._database_url = database_url
            self.db_host: str = os.getenv("DB_HOST", "localhost")
            self.db_port: int = int(os.getenv("DB_PORT", "5432"))
            self.db_user: str = os.getenv("DB_USER", "postgres")
            self.db_password: str = os.getenv("DB_PASSWORD", "2545")
            self.db_name: str = os.getenv("DB_NAME", "autoria")
        else:
            self.db_host: str = os.getenv("DB_HOST", "localhost")
            self.db_port: int = int(os.getenv("DB_PORT", "5432"))
            self.db_user: str = os.getenv("DB_USER", "postgres")
            self.db_password: str = os.getenv("DB_PASSWORD", "2545")
            self.db_name: str = os.getenv("DB_NAME", "autoria")
            self._database_url = None
        
    @property
    def database_url(self) -> str:
        if self._database_url:
            return self._database_url
        return (
            f"postgresql+asyncpg://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
        )


db_config = DatabaseConfig()
