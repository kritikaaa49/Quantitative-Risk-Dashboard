import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Quantitative Risk Intelligence Dashboard"
    API_V1_STR: str = "/api"
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "SUPER_SECRET_QUANT_KEY_12345!@#$")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Databases
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql+asyncpg://postgres:postgres@db:5432/quant_risk"
    )
    SQLITE_FALLBACK_URL: str = "sqlite+aiosqlite:///./risk_dashboard.db"
    
    # CORS
    CORS_ORIGINS: list[str] = ["*"]
    
    # Real-time WebSocket settings
    WS_TICK_RATE_SECONDS: float = 1.0

    class Config:
        case_sensitive = True

settings = Settings()
