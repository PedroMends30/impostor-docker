"""Cliente Redis assíncrono (conexão TCP nativa, lazy).

Conexão persistente é obrigatória: o Socket.io Redis Manager usa pub/sub
nativo e as operações de estado (voto, entrada) rendem mais em TCP do que
em HTTP-por-operação (motivo de evitar Upstash REST-only aqui).
"""
from __future__ import annotations

from typing import Optional

import redis.asyncio as redis

from app.config import settings

_client: Optional["redis.Redis"] = None


def get_redis() -> "redis.Redis":
    """Retorna um cliente único e reaproveitado. `from_url` não conecta até o
    primeiro comando, então importar este módulo é seguro (útil em testes)."""
    global _client
    if _client is None:
        _client = redis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
        )
    return _client


async def close_redis() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
