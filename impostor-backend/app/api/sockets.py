"""Handlers do Socket.io. Importar este módulo registra os eventos via
decorators. Autenticação por session_token amarrado a (codigo, player_id).

Reconexão: ao reenviar o token no `join_room`, o novo socket_id é reassociado
ao player existente, sem perder voto/papel já sorteado.
"""
from __future__ import annotations

from pydantic import ValidationError

from app.api import broadcast
from app.api.security import autenticar_token
from app.core.sio import sio
from app.domain.models import GameStatus, JoinRoomPayload, YourRolePayload
from app.domain.wordbank import dica_de
from app.infra.repository import SessionRepository


@sio.event
async def connect(sid: str, environ: dict, auth: dict | None = None) -> None:
    # conexão anônima; identidade só se confirma no join_room com token
    return None


@sio.event
async def join_room(sid: str, data: dict) -> dict:
    try:
        payload = JoinRoomPayload(**(data or {}))
    except ValidationError as e:
        return {"ok": False, "erro": "payload inválido", "detalhe": e.errors()}

    try:
        codigo, jogador = await autenticar_token(payload.session_token)
    except Exception:
        return {"ok": False, "erro": "token inválido"}

    repo = SessionRepository()
    jogador.socket_id = sid
    jogador.conectado = True
    await repo.salvar_jogador(codigo, jogador)

    await sio.enter_room(sid, codigo)
    await sio.save_session(sid, {"codigo": codigo, "player_id": jogador.id})

    # Recupera o papel privado em reconexão / late-join. your_role é per-socket e
    # irrecuperável via REST: quem (re)entra com a rodada em andamento precisa
    # reouvi-lo agora, senão o front nunca renderiza a role.
    sessao = await repo.get_sessao(codigo)  # <-- confirme o nome do método de load
    if (
        sessao
        and sessao.status in (GameStatus.EM_RODADA, GameStatus.VOTACAO)
        and sessao.impostor_id
    ):
        eh_impostor = jogador.id == sessao.impostor_id
        await broadcast.enviar_papel(
            sid,
            YourRolePayload(
                eh_impostor=eh_impostor,
                palavra=None if eh_impostor else sessao.palavra_secreta,
                dica=dica_de(sessao.palavra_secreta) if eh_impostor else None,
            ),
        )

    await broadcast.player_joined(codigo, jogador)
    return {"ok": True, "codigo": codigo, "player_id": jogador.id}


@sio.event
async def leave_room(sid: str, data: dict | None = None) -> dict:
    sess = await sio.get_session(sid)
    if not sess:
        return {"ok": True}
    codigo, player_id = sess["codigo"], sess["player_id"]
    repo = SessionRepository()
    jogador = await repo.get_jogador(codigo, player_id)
    if jogador:
        jogador.conectado = False
        jogador.socket_id = None
        await repo.salvar_jogador(codigo, jogador)
    await sio.leave_room(sid, codigo)
    await broadcast.player_left(codigo, player_id)
    return {"ok": True}


@sio.event
async def disconnect(sid: str) -> None:
    # Período de graça: marca desconectado mas NÃO remove da sessão, para que
    # uma queda de wifi não estrague a rodada. Limpeza definitiva fica a cargo
    # do TTL da sessão ou de um /sair explícito.
    sess = await sio.get_session(sid)
    if not sess:
        return
    codigo, player_id = sess["codigo"], sess["player_id"]
    repo = SessionRepository()
    jogador = await repo.get_jogador(codigo, player_id)
    if jogador:
        jogador.conectado = False
        jogador.socket_id = None
        await repo.salvar_jogador(codigo, jogador)
