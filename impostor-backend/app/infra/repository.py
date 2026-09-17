"""Camada que traduz domínio <-> Redis. Ninguém acima daqui vê chaves Redis.

Chaves:
    sessao:{codigo}                -> JSON do SessionModel
    sessao:{codigo}:jogadores      -> hash { player_id: PlayerModel json }
    sessao:{codigo}:historico      -> list de RoundResult json
    token:{token}                  -> "codigo:player_id"

TTL em todas as chaves de sessão => auto-limpeza sem cron.
Token é stateful (lookup em Redis) em vez de JWT: sem gestão de secret,
revogação trivial e Redis já está no caminho. Trade-off: um round-trip a
mais por request autenticado (desprezível para o volume deste jogo).
"""
from __future__ import annotations

import json
import secrets
import uuid
from typing import Optional

from app.config import settings
from app.domain.models import PlayerModel, RoundResult, SessionModel
from app.infra.redis_client import get_redis

_ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem O/0/I/1 ambíguos


def _k_sessao(codigo: str) -> str:
    return f"sessao:{codigo}"


def _k_jogadores(codigo: str) -> str:
    return f"sessao:{codigo}:jogadores"


def _k_historico(codigo: str) -> str:
    return f"sessao:{codigo}:historico"


def _k_token(token: str) -> str:
    return f"token:{token}"


class SessionRepository:
    def __init__(self) -> None:
        self.r = get_redis()

    # ---- geração de identificadores ------------------------------------- #
    def novo_player_id(self) -> str:
        return uuid.uuid4().hex

    async def gerar_codigo_unico(self) -> str:
        for _ in range(20):
            codigo = "".join(secrets.choice(_ALFABETO) for _ in range(settings.codigo_len))
            if not await self.r.exists(_k_sessao(codigo)):
                return codigo
        raise RuntimeError("não foi possível gerar código único de sessão")

    # ---- TTL ------------------------------------------------------------ #
    async def _touch(self, codigo: str) -> None:
        ttl = settings.session_ttl_seconds
        async with self.r.pipeline(transaction=False) as pipe:
            pipe.expire(_k_sessao(codigo), ttl)
            pipe.expire(_k_jogadores(codigo), ttl)
            pipe.expire(_k_historico(codigo), ttl)
            await pipe.execute()

    # ---- sessão --------------------------------------------------------- #
    async def salvar_sessao(self, s: SessionModel) -> None:
        await self.r.set(_k_sessao(s.codigo), s.model_dump_json())
        await self._touch(s.codigo)

    async def get_sessao(self, codigo: str) -> Optional[SessionModel]:
        raw = await self.r.get(_k_sessao(codigo))
        return SessionModel.model_validate_json(raw) if raw else None

    async def existe_sessao(self, codigo: str) -> bool:
        return bool(await self.r.exists(_k_sessao(codigo)))

    async def apagar_sessao(self, codigo: str) -> None:
        await self.r.delete(_k_sessao(codigo), _k_jogadores(codigo), _k_historico(codigo))

    # ---- jogadores ------------------------------------------------------ #
    async def salvar_jogador(self, codigo: str, p: PlayerModel) -> None:
        await self.r.hset(_k_jogadores(codigo), p.id, p.model_dump_json())
        await self._touch(codigo)

    async def get_jogador(self, codigo: str, player_id: str) -> Optional[PlayerModel]:
        raw = await self.r.hget(_k_jogadores(codigo), player_id)
        return PlayerModel.model_validate_json(raw) if raw else None

    async def listar_jogadores(self, codigo: str) -> list[PlayerModel]:
        bruto = await self.r.hgetall(_k_jogadores(codigo))
        return [PlayerModel.model_validate_json(v) for v in bruto.values()]

    async def remover_jogador(self, codigo: str, player_id: str) -> None:
        await self.r.hdel(_k_jogadores(codigo), player_id)

    async def resetar_votos(self, codigo: str) -> None:
        jogadores = await self.listar_jogadores(codigo)
        for p in jogadores:
            if p.voto is not None:
                p.voto = None
                await self.r.hset(_k_jogadores(codigo), p.id, p.model_dump_json())

    # ---- histórico ------------------------------------------------------ #
    async def append_historico(self, codigo: str, r: RoundResult) -> None:
        await self.r.rpush(_k_historico(codigo), r.model_dump_json())
        await self._touch(codigo)

    async def get_historico(self, codigo: str) -> list[RoundResult]:
        itens = await self.r.lrange(_k_historico(codigo), 0, -1)
        return [RoundResult.model_validate_json(i) for i in itens]

    # ---- tokens (auth) -------------------------------------------------- #
    async def criar_token(self, codigo: str, player_id: str) -> str:
        token = secrets.token_urlsafe(24)
        await self.r.set(
            _k_token(token), f"{codigo}:{player_id}", ex=settings.token_ttl_seconds
        )
        return token

    async def resolver_token(self, token: str) -> Optional[tuple[str, str]]:
        raw = await self.r.get(_k_token(token))
        if not raw:
            return None
        codigo, _, player_id = raw.partition(":")
        return codigo, player_id
