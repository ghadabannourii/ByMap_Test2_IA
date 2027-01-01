"""
Configuration centrale de l'application.

Utilise pydantic-settings pour lire les variables d'environnement
depuis le fichier .env ou l'environnement système.
Toutes les valeurs sensibles (clés API) restent hors du code source.
"""

from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Paramètres de l'application chargés depuis les variables d'environnement.

    pydantic-settings lit automatiquement le fichier .env si présent,
    puis les variables d'environnement système (priorité supérieure).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # ignorer les variables inconnues dans .env
    )

    # ── Application ───────────────────────────────────────────────────────────
    app_env: Literal["development", "staging", "production"] = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # ── CORS ──────────────────────────────────────────────────────────────────
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173", "http://localhost:4173"]
    )

    # ── Base de données ───────────────────────────────────────────────────────
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/copilot_pro"

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, v: str) -> str:
        """
        Render injecte DATABASE_URL sous la forme postgresql://...
        SQLAlchemy async avec psycopg3 requiert postgresql+psycopg://...
        Cette conversion est automatique et transparente.
        """
        if isinstance(v, str) and v.startswith("postgresql://"):
            return v.replace("postgresql://", "postgresql+psycopg://", 1)
        return v

    # ── Fournisseur LLM ───────────────────────────────────────────────────────
    llm_provider: Literal["groq", "ollama", "stub"] = "groq"

    # ── Groq ──────────────────────────────────────────────────────────────────
    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.8-27b"
    groq_timeout: int = 30

    # ── Ollama ────────────────────────────────────────────────────────────────
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_timeout: int = 60

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """
        Accepte soit une liste Python, soit une chaîne séparée par des virgules.
        Exemple dans .env : CORS_ORIGINS=http://localhost:3000,http://localhost:5173
        """
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        """Vrai si l'application tourne en mode production."""
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        """Vrai si l'application tourne en mode développement."""
        return self.app_env == "development"


# Instance unique partagée dans toute l'application (pattern Singleton).
# Les autres modules l'importent avec : from app.core.config import settings
settings = Settings()
