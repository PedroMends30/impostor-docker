import logging
import os

from redis.asyncio import Redis
from redis.exceptions import RedisError
from starlette.responses import JSONResponse

log = logging.getLogger(__name__)
redis = Redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))


class RateLimitMiddleware:
    """Janela fixa por IP, aplicada às rotas HTTP."""

    def __init__(self, app, limit: int = 120, window: int = 60):
        self.app, self.limit, self.window = app, limit, window

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] == "OPTIONS":
            return await self.app(scope, receive, send)

        # O Caddy preenche X-Forwarded-For; o backend só é acessível por ele
        forwarded = dict(scope["headers"]).get(b"x-forwarded-for", b"").decode()
        client = scope.get("client") or ("desconhecido", 0)
        ip = forwarded.split(",")[-1].strip() or client[0]
        key = f"ratelimit:{ip}"

        try:
            async with redis.pipeline(transaction=True) as pipe:
                pipe.incr(key)
                pipe.expire(key, self.window, nx=True)  # requer Redis 7+
                count, _ = await pipe.execute()
        except RedisError:
            log.warning("Redis indisponível, rate limit ignorado")
            count = 0

        if count > self.limit:
            response = JSONResponse(
                {"detail": "Muitas requisições, tente novamente em instantes."},
                status_code=429,
                headers={"Retry-After": str(self.window)},
            )
            return await response(scope, receive, send)

        await self.app(scope, receive, send)