"""
Configurações centralizadas do Job Hunter AI.
Lidas do arquivo .env via Pydantic Settings.
"""

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Banco de Dados ─────────────────────────────────────────────────────────
    db_host: str = Field(default="host.docker.internal")
    db_port: int = Field(default=3306)
    db_name: str = Field(default="job_hunter")
    db_user: str = Field(default="root")
    db_password: str = Field(default="")

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset=utf8mb4"
        )

    # ── Groq (LLM) ────────────────────────────────────────────────────────────
    groq_api_key: str = Field(default="")
    groq_model: str = Field(default="llama3-70b-8192")

    # ── Telegram ──────────────────────────────────────────────────────────────
    telegram_bot_token: str = Field(default="")
    telegram_chat_id: str = Field(default="")

    # ── Coleta ────────────────────────────────────────────────────────────────
    collector_request_delay_min: float = Field(default=3.0)
    collector_request_delay_max: float = Field(default=7.0)

    # Score mínimo da IA (0-100) para gerar notificação
    ai_minimum_score: int = Field(default=60)

    # ── LinkedIn ──────────────────────────────────────────────────────────────
    linkedin_email: str = Field(default="")
    linkedin_password: str = Field(default="")

    # ── Logging ───────────────────────────────────────────────────────────────
    log_level: str = Field(default="INFO")
    log_dir: str = Field(default="logs")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retorna instância singleton das configurações."""
    return Settings()
