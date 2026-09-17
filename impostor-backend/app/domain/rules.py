"""Regras de negócio puras: sorteios e apuração.

Funções determinísticas quando recebem um `rng` (random.Random) — o que as
torna testáveis sem tocar em Redis/Socket.io. Todo sorteio acontece aqui,
no servidor, nunca no cliente.
"""
from __future__ import annotations

import random
from collections import Counter
from typing import Optional

from app.domain.models import Vencedor


def _rng(rng: Optional[random.Random]) -> random.Random:
    return rng if rng is not None else random


def sortear_impostor(
    jogadores_ids: list[str],
    historico_impostores: list[str],
    janela: int = 2,
    rng: Optional[random.Random] = None,
) -> str:
    """Sorteia 1 impostor evitando repetir os das últimas `janela` rodadas.

    Fallback: se a restrição esgotar os candidatos (grupo pequeno + histórico
    longo), ignora o histórico para não travar o sorteio.
    """
    if not jogadores_ids:
        raise ValueError("sem jogadores para sortear impostor")
    recentes = set(historico_impostores[-janela:]) if janela > 0 else set()
    candidatos = [j for j in jogadores_ids if j not in recentes] or list(jogadores_ids)
    return _rng(rng).choice(candidatos)


def sortear_palavra(
    palavras: list[str],
    usadas: list[str],
    rng: Optional[random.Random] = None,
) -> str:
    """Sorteia palavra sem repetir na mesma sessão; reseta se esgotar."""
    if not palavras:
        raise ValueError("banco de palavras vazio")
    usadas_set = set(usadas)
    disponiveis = [p for p in palavras if p not in usadas_set] or list(palavras)
    return _rng(rng).choice(disponiveis)


def sortear_quem_comeca(
    jogadores_ids: list[str],
    ultimo_que_comecou: Optional[str] = None,
    rng: Optional[random.Random] = None,
) -> str:
    """Sorteia quem inicia, evitando repetir o primeiro da rodada anterior."""
    if not jogadores_ids:
        raise ValueError("sem jogadores para definir início")
    candidatos = [j for j in jogadores_ids if j != ultimo_que_comecou] or list(jogadores_ids)
    return _rng(rng).choice(candidatos)


def ordem_de_fala(
    jogadores_ids: list[str],
    quem_comeca_id: str,
) -> list[str]:
    """Rotaciona a lista para começar em `quem_comeca_id`, preservando a ordem."""
    if quem_comeca_id not in jogadores_ids:
        return list(jogadores_ids)
    i = jogadores_ids.index(quem_comeca_id)
    return jogadores_ids[i:] + jogadores_ids[:i]


def apurar_votacao(votos: dict[str, str], impostor_id: str) -> Vencedor:
    """Decide o vencedor.

    GRUPO vence apenas se o impostor for o único mais votado.
    Empate no topo ou acerto em outro jogador => IMPOSTOR vence (regra padrão
    de "o grupo precisa cravar o impostor").
    """
    if not votos:
        return Vencedor.IMPOSTOR
    contagem = Counter(votos.values())
    maximo = max(contagem.values())
    mais_votados = [alvo for alvo, n in contagem.items() if n == maximo]
    if len(mais_votados) == 1 and mais_votados[0] == impostor_id:
        return Vencedor.GRUPO
    return Vencedor.IMPOSTOR
