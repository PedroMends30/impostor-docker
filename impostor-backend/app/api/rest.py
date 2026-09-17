"""Rotas REST = comandos que mudam estado. O resultado para todos é propagado
via WebSocket; a resposta REST só confirma que o comando foi aceito.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.api.security import AutenticadoDep, exigir_host, get_sessao_ou_404
from app.domain.models import (
    CriarSessaoPayload,
    EntrarPayload,
    GameStatus,
    VotarPayload,
)
from app.domain.state_machine import pode_transicionar
from app.infra.repository import SessionRepository
from app.services.game_service import GameService, RegraDeNegocio

router = APIRouter(prefix="/sessoes", tags=["sessoes"])


def _svc() -> GameService:
    return GameService()


@router.post("", status_code=201)
async def criar_sessao(body: CriarSessaoPayload) -> dict:
    sessao, host, token = await _svc().criar_sessao(body.apelido, body.categoria)
    return {
        "codigo": sessao.codigo,
        "player_id": host.id,
        "session_token": token,
        "is_host": True,
    }


@router.post("/{codigo}/entrar", status_code=201)
async def entrar(codigo: str, body: EntrarPayload) -> dict:
    sessao = await get_sessao_ou_404(codigo)
    if sessao.status == GameStatus.ENCERRADA:
        raise HTTPException(status.HTTP_409_CONFLICT, "sessão encerrada")
    jogador, token = await _svc().entrar(sessao, body.apelido)
    return {"codigo": codigo, "player_id": jogador.id, "session_token": token, "is_host": False}


@router.get("/{codigo}")
async def estado(codigo: str) -> dict:
    sessao = await get_sessao_ou_404(codigo)
    jogadores = await SessionRepository().listar_jogadores(codigo)
    return {
        **sessao.resumo_publico(),
        "jogadores": [
            {"id": p.id, "apelido": p.apelido, "is_host": p.is_host, "conectado": p.conectado}
            for p in jogadores
        ],
    }


@router.post("/{codigo}/iniciar")
async def iniciar(codigo: str, auth: AutenticadoDep) -> dict:
    _, jogador = auth
    sessao = await get_sessao_ou_404(codigo)
    exigir_host(sessao, jogador)
    if not pode_transicionar(sessao.status, "iniciar"):
        raise HTTPException(status.HTTP_409_CONFLICT, f"não é possível iniciar a partir de {sessao.status.value}")
    try:
        sessao = await _svc().iniciar_rodada(sessao)
    except RegraDeNegocio as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    return {"status": sessao.status.value, "rodada": sessao.rodada}


@router.post("/{codigo}/votacao")
async def abrir_votacao(codigo: str, auth: AutenticadoDep) -> dict:
    _, jogador = auth
    sessao = await get_sessao_ou_404(codigo)
    exigir_host(sessao, jogador)
    if not pode_transicionar(sessao.status, "abrir_votacao"):
        raise HTTPException(status.HTTP_409_CONFLICT, "abertura de votação não permitida agora")
    sessao = await _svc().abrir_votacao(sessao)
    return {"status": sessao.status.value}


@router.post("/{codigo}/votar")
async def votar(codigo: str, body: VotarPayload, auth: AutenticadoDep) -> dict:
    codigo_tok, jogador = auth
    if codigo_tok != codigo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "token não pertence a esta sessão")
    sessao = await get_sessao_ou_404(codigo)
    try:
        await _svc().votar(sessao, jogador, body.alvo_id)
    except RegraDeNegocio as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    return {"ok": True}


@router.post("/{codigo}/revelar")
async def revelar(codigo: str, auth: AutenticadoDep) -> dict:
    _, jogador = auth
    sessao = await get_sessao_ou_404(codigo)
    exigir_host(sessao, jogador)
    try:
        resultado = await _svc().revelar(sessao)
    except RegraDeNegocio as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    return {"status": GameStatus.RESULTADO.value, "vencedor": resultado.vencedor.value}


@router.post("/{codigo}/nova-rodada")
async def nova_rodada(codigo: str, auth: AutenticadoDep) -> dict:
    _, jogador = auth
    sessao = await get_sessao_ou_404(codigo)
    exigir_host(sessao, jogador)
    if not pode_transicionar(sessao.status, "nova_rodada"):
        raise HTTPException(status.HTTP_409_CONFLICT, "nova rodada só a partir de RESULTADO")
    sessao = await _svc().nova_rodada(sessao)
    return {"status": sessao.status.value}


@router.delete("/{codigo}/sair")
async def sair(codigo: str, auth: AutenticadoDep) -> dict:
    codigo_tok, jogador = auth
    if codigo_tok != codigo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "token não pertence a esta sessão")
    repo = SessionRepository()
    await repo.remover_jogador(codigo, jogador.id)
    from app.api import broadcast  # import tardio evita ciclo em tempo de import
    await broadcast.player_left(codigo, jogador.id)
    return {"ok": True}
