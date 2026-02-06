"""
Configuration for database connections.
Uses Docker hostnames when running in container.
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Database credentials
    db_user: str = "postgres"
    db_password: str = "postgres"
    db_name: str = "saasdb"

    # Docker hostnames (internal port 5432 for all)
    primary_host: str = "primary"
    replica1_host: str = "replica1"
    replica2_host: str = "replica2"
    db_port: int = 5432

    @property
    def primary_dsn(self) -> str:
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.primary_host}:{self.db_port}/{self.db_name}"

    @property
    def replica1_dsn(self) -> str:
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.replica1_host}:{self.db_port}/{self.db_name}"

    @property
    def replica2_dsn(self) -> str:
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.replica2_host}:{self.db_port}/{self.db_name}"

    class Config:
        env_prefix = "API_"


settings = Settings()
