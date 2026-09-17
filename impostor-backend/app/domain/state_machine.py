"""Máquina de estados da sessão (pura, sem I/O).

    LOBBY --iniciar--> EM_RODADA --abrir_votacao--> VOTACAO
        --revelar--> RESULTADO --nova_rodada--> LOBBY
    (qualquer estado ativo --encerrar--> ENCERRADA)

Toda transição é validada no servidor antes de mutar estado. Nunca confiar
no cliente sobre "de qual estado ele acha que está saindo".
"""
from __future__ import annotations

from app.domain.models import GameStatus

# ação -> estado resultante, por estado atual
_TRANSICOES: dict[GameStatus, dict[str, GameStatus]] = {
    GameStatus.LOBBY: {
        "iniciar": GameStatus.EM_RODADA,
        "encerrar": GameStatus.ENCERRADA,
    },
    GameStatus.EM_RODADA: {
        "abrir_votacao": GameStatus.VOTACAO,
        "encerrar": GameStatus.ENCERRADA,
    },
    GameStatus.VOTACAO: {
        "revelar": GameStatus.RESULTADO,
        "encerrar": GameStatus.ENCERRADA,
    },
    GameStatus.RESULTADO: {
        "nova_rodada": GameStatus.LOBBY,
        "encerrar": GameStatus.ENCERRADA,
    },
    GameStatus.ENCERRADA: {},
}


class TransicaoInvalida(Exception):
    def __init__(self, atual: GameStatus, acao: str):
        super().__init__(f"transição inválida: {acao!r} a partir de {atual.value}")
        self.atual = atual
        self.acao = acao


def pode_transicionar(atual: GameStatus, acao: str) -> bool:
    return acao in _TRANSICOES.get(atual, {})


def proximo_estado(atual: GameStatus, acao: str) -> GameStatus:
    destino = _TRANSICOES.get(atual, {}).get(acao)
    if destino is None:
        raise TransicaoInvalida(atual, acao)
    return destino
