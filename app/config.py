"""
Configuration settings for the application.
Uses pydantic-settings for environment variable management.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    app_name: str = "SoilGrids API Backend"
    app_version: str = "1.0.0"
    debug: bool = False
    mock_mode: bool = False
    
    # Redis
    redis_url: str = "redis://redis:6379"
    cache_ttl: int = 86400  # 24 hours in seconds
    
    # SoilGrids API
    # Main API is down (502), using dev API
    soilgrids_base_url: str = "https://dev-rest.isric.org/soilgrids/v2.0"
    api_timeout: int = 30  # seconds
    
    # CORS
    cors_origins: list[str] = ["*"]
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
