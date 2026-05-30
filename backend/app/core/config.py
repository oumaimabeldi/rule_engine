from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    
    # Projet général
    
    PROJECT_NAME: str = "Rule Engine - BourseDesCredits"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    
    # JWT & Authentification
    
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    OTHER_PLATFORM_URL: str = ""
    OTHER_PLATFORM_KEY: str = ""
  
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",
    ]

    # Environnement
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"         
    )


# Instance globale à importer partout
settings = Settings()