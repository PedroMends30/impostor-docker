"""Modelos de domínio e de transporte (Pydantic v2).

Nada aqui conhece Redis ou Socket.io. São apenas dados validados.
"""
from __future__ import annotations

import time
from enum import Enum
from typing import Annotated, Optional

from pydantic import BaseModel, BeforeValidator, Field, field_validator

from app.domain.wordbank import CATEGORIAS


def _limpa_apelido(v: object) -> object:
    # roda antes da checagem de tamanho: "<>" ou "   " não passam
    if isinstance(v, str):
        return v.replace("<", "").replace(">", "").strip()
    return v


Apelido = Annotated[str, BeforeValidator(_limpa_apelido), Field(min_length=1, max_length=24)]


# --------------------------------------------------------------------------- #
# Enums
# --------------------------------------------------------------------------- #
class GameStatus(str, Enum):
    LOBBY = "LOBBY"
    EM_RODADA = "EM_RODADA"
    VOTACAO = "VOTACAO"
    RESULTADO = "RESULTADO"
    ENCERRADA = "ENCERRADA"


class Vencedor(str, Enum):
    IMPOSTOR = "IMPOSTOR"
    GRUPO = "GRUPO"


# --------------------------------------------------------------------------- #
# Entidades persistidas
# --------------------------------------------------------------------------- #
class PlayerModel(BaseModel):
    id: str
    apelido: Apelido
    is_host: bool = False
    conectado: bool = False
    socket_id: Optional[str] = None
    # alvo do voto na fase de VOTACAO; None = ainda não votou
    voto: Optional[str] = None


class RoundResult(BaseModel):
    rodada: int
    impostor_id: str
    palavra: str
    quem_comecou_id: str
    votos: dict[str, str] = Field(default_factory=dict)  # votante_id -> alvo_id
    vencedor: Vencedor


class SessionModel(BaseModel):
    codigo: str
    status: GameStatus = GameStatus.LOBBY
    host_id: str
    categoria: Optional[str] = None
    # segredos da rodada corrente — NUNCA serializar para o cliente errado
    palavra_secreta: Optional[str] = None
    impostor_id: Optional[str] = None
    jogador_que_comeca_id: Optional[str] = None
    rodada: int = 0
    criada_em: float = Field(default_factory=time.time)

    def resumo_publico(self) -> dict:
        """Projeção segura para broadcast: sem palavra nem impostor."""
        return {
            "codigo": self.codigo,
            "status": self.status.value,
            "host_id": self.host_id,
            "categoria": self.categoria,
            "rodada": self.rodada,
            "jogador_que_comeca_id": self.jogador_que_comeca_id,
        }


# --------------------------------------------------------------------------- #
# Payloads de entrada (REST body / eventos WS cliente -> servidor)
# --------------------------------------------------------------------------- #
class CriarSessaoPayload(BaseModel):
    apelido: Apelido
    categoria: Optional[str] = None

    @field_validator("categoria")
    @classmethod
    def _categoria_existe(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in CATEGORIAS:
            raise ValueError("categoria inexistente")
        return v


class EntrarPayload(BaseModel):
    apelido: Apelido


class VotarPayload(BaseModel):
    alvo_id: str


class JoinRoomPayload(BaseModel):
    """Evento WS: cliente reassocia seu socket ao player já existente."""
    session_token: str


# --------------------------------------------------------------------------- #
# Payloads de saída (servidor -> cliente)
# --------------------------------------------------------------------------- #
class YourRolePayload(BaseModel):
    """Privado, emitido só para o socket do jogador dono do papel."""
    eh_impostor: bool
    palavra: Optional[str] = None   # None quando eh_impostor=True
    dica: Optional[str] = None      # <-- NOVO: preenchido só para o impostor


class GameStartedPayload(BaseModel):
    rodada: int
    quem_comeca_id: str
    ordem: list[str]  # ordem de fala sugerida


class VoteProgressPayload(BaseModel):
    votos_recebidos: int
    total_jogadores: int


class ResultsPayload(BaseModel):
    impostor_id: str
    palavra: str
    votos: dict[str, str]
    vencedor: Vencedor
