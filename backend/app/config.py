from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    DB_HOST: str = "localhost"
    DB_NAME: str = "contratos_eleitorais"
    DB_USER: str = "admin"
    DB_PASSWORD: str = ""
    SECRET_KEY: str = "your-secret-key-here"
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    ADMIN_USER: str = "admin"
    ADMIN_PASSWORD: str = "admin123"
    APP_NAME: str = "Sistema de Contratos Eleitorais"
    APP_VERSION: str = "2.0.0"
    BASE_URL: str = "http://localhost"

    def link_contrato(self, token: str) -> str:
        """Gera o link público do contrato, adicionando bypass do ngrok se necessário."""
        base = f"{self.BASE_URL}/contrato/{token}"
        if "ngrok" in self.BASE_URL:
            base += "?ngrok-skip-browser-warning=true"
        return base

    class Config:
        env_file = ".env"

settings = Settings()
DATABASE_URL = f"postgresql://{settings.DB_USER}:{settings.DB_PASSWORD}@{settings.DB_HOST}/{settings.DB_NAME}"
