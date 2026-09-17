"""Instância única do servidor Socket.io (ASGI).

AsyncRedisManager habilita pub/sub entre múltiplas instâncias do processo —
sem ele, rodar 2+ workers quebraria o broadcast entre salas. A construção é
lazy: não abre conexão até o servidor começar a emitir/escutar.
"""
from __future__ import annotations

import socketio

from app.config import settings

_manager = socketio.AsyncRedisManager(settings.redis_url)

sio = socketio.AsyncServer(
    async_mode="asgi",
    client_manager=_manager,
    cors_allowed_origins=settings.cors_list if settings.cors_list != ["*"] else "*",
    logger=False,
    engineio_logger=False,
)
