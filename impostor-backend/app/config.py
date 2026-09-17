"""Configuração via variáveis de ambiente (pydantic-settings)."""
from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    redis_url: str = "redis://localhost:6379/0"
    session_ttl_seconds: int = 6 * 60 * 60
    token_ttl_seconds: int = 6 * 60 * 60
    # CSV; "*" só para dev. Em produção restrinja à origem do frontend.
    cors_origins: str = "*"
    min_jogadores: int = 3
    janela_nao_repetir_impostor: int = 2
    codigo_len: int = 4
    log_level: str = "INFO"

    @property
    def cors_list(self) -> list[str]:
        if not self.cors_origins or self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
