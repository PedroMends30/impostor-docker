"""Autenticação/autorização compartilhada por REST e WS.

`autenticar` traduz um session_token em (codigo, PlayerModel), reaproveitável
nos dois lados. `exigir_host` cobre ações privilegiadas (iniciar, revelar,
nova-rodada), sempre revalidando contra o host_id atual da sessão.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status

from app.domain.models import PlayerModel, SessionModel
from app.infra.repository import SessionRepository


async def autenticar_token(token: str) -> tuple[str, PlayerModel]:
    repo = SessionRepository()
    par = await repo.resolver_token(token)
    if not par:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token inválido ou expirado")
    codigo, player_id = par
    jogador = await repo.get_jogador(codigo, player_id)
    if not jogador:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "jogador não encontrado na sessão")
    return codigo, jogador


async def get_autenticado(
    x_session_token: Annotated[str | None, Header()] = None,
) -> tuple[str, PlayerModel]:
    if not x_session_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "header X-Session-Token ausente")
    return await autenticar_token(x_session_token)


async def get_sessao_ou_404(codigo: str) -> SessionModel:
    repo = SessionRepository()
    sessao = await repo.get_sessao(codigo)
    if not sessao:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "sessão não encontrada")
    return sessao


def exigir_host(sessao: SessionModel, jogador: PlayerModel) -> None:
    if jogador.id != sessao.host_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "ação restrita ao host")


AutenticadoDep = Annotated[tuple[str, PlayerModel], Depends(get_autenticado)]
