"""Emissão de eventos WebSocket.

Ponto crítico de segurança: `your_role` é emitido para `room=socket_id` do
jogador dono do papel — nunca em broadcast para a sala. Assim ninguém
inspeciona o tráfego alheio para descobrir a palavra/impostor.

Rooms do Socket.io = código da sessão (1:1), então broadcast é `room=codigo`.
"""
from __future__ import annotations

from app.core.sio import sio
from app.domain.models import (
    GameStartedPayload,
    PlayerModel,
    ResultsPayload,
    RoundResult,
    SessionModel,
    VoteProgressPayload,
    YourRolePayload,
)


def _jogador_publico(p: PlayerModel) -> dict:
    return {"id": p.id, "apelido": p.apelido, "is_host": p.is_host, "conectado": p.conectado}


async def player_joined(codigo: str, p: PlayerModel) -> None:
    await sio.emit("player_joined", _jogador_publico(p), room=codigo)


async def player_left(codigo: str, player_id: str) -> None:
    await sio.emit("player_left", {"id": player_id}, room=codigo)


async def game_started(codigo: str, payload: GameStartedPayload) -> None:
    # broadcast SEM a palavra e SEM o impostor
    await sio.emit("game_started", payload.model_dump(mode="json"), room=codigo)


async def enviar_papel(socket_id: str, payload: YourRolePayload) -> None:
    # privado: só para o socket daquele jogador
    await sio.emit("your_role", payload.model_dump(mode="json"), room=socket_id)


async def vote_progress(codigo: str, payload: VoteProgressPayload) -> None:
    await sio.emit("vote_submitted", payload.model_dump(mode="json"), room=codigo)


async def results_revealed(codigo: str, resultado: RoundResult) -> None:
    payload = ResultsPayload(
        impostor_id=resultado.impostor_id,
        palavra=resultado.palavra,
        votos=resultado.votos,
        vencedor=resultado.vencedor,
    )
    await sio.emit("results_revealed", payload.model_dump(mode="json"), room=codigo)


async def round_reset(codigo: str, sessao: SessionModel) -> None:
    await sio.emit("round_reset", sessao.resumo_publico(), room=codigo)


async def session_closed(codigo: str) -> None:
    await sio.emit("session_closed", {"codigo": codigo}, room=codigo)
