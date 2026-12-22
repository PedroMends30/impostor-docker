"""Montagem final: FastAPI (REST) + python-socketio (WS) no mesmo processo ASGI.

    socket_app = ASGIApp(sio, other_asgi_app=fastapi_app)

É `asgi_app` que sobe no Uvicorn/Gunicorn — não o FastAPI puro:
    uvicorn app.main:asgi_app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.rate_limit import RateLimitMiddleware

from app.api.rest import router as rest_router
from app.config import settings
from app.core.sio import sio
from app.infra.redis_client import close_redis

# registra os handlers de socket (efeito colateral do import dos decorators)
import app.api.sockets  # noqa: F401,E402

fastapi_app = FastAPI(title="Impostor Game API", version="1.0.0")

fastapi_app.add_middleware(RateLimitMiddleware, limit=120, window=60)

fastapi_app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

fastapi_app.include_router(rest_router)


@fastapi_app.get("/health", tags=["infra"])
async def health() -> dict:
    return {"status": "ok"}


@fastapi_app.on_event("shutdown")
async def _shutdown() -> None:
    await close_redis()


# app final servido pelo Uvicorn
asgi_app = socketio.ASGIApp(sio, other_asgi_app=fastapi_app)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:asgi_app", host="0.0.0.0", port=8000, reload=True)
