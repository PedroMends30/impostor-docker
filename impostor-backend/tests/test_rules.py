import random

import pytest

from app.domain.models import Vencedor
from app.domain import rules


def _rng():
    return random.Random(42)


def test_sortear_impostor_evita_recentes():
    jogadores = ["a", "b", "c"]
    # a e b foram impostores nas últimas 2 rodadas -> só sobra c
    escolhido = rules.sortear_impostor(jogadores, ["a", "b"], janela=2, rng=_rng())
    assert escolhido == "c"


def test_sortear_impostor_fallback_quando_esgota():
    jogadores = ["a", "b"]
    # ambos recentes; fallback deve ignorar histórico e escolher qualquer um
    escolhido = rules.sortear_impostor(jogadores, ["a", "b"], janela=2, rng=_rng())
    assert escolhido in jogadores


def test_sortear_impostor_sem_jogadores():
    with pytest.raises(ValueError):
        rules.sortear_impostor([], [], rng=_rng())


def test_sortear_palavra_nao_repete_na_sessao():
    palavras = ["x", "y", "z"]
    escolhida = rules.sortear_palavra(palavras, usadas=["x", "y"], rng=_rng())
    assert escolhida == "z"


def test_sortear_palavra_reset_quando_todas_usadas():
    palavras = ["x", "y"]
    escolhida = rules.sortear_palavra(palavras, usadas=["x", "y"], rng=_rng())
    assert escolhida in palavras


def test_sortear_quem_comeca_evita_repetir():
    jogadores = ["a", "b"]
    escolhido = rules.sortear_quem_comeca(jogadores, ultimo_que_comecou="a", rng=_rng())
    assert escolhido == "b"


def test_ordem_de_fala_rotaciona():
    assert rules.ordem_de_fala(["a", "b", "c"], "b") == ["b", "c", "a"]


def test_ordem_de_fala_id_inexistente_preserva():
    assert rules.ordem_de_fala(["a", "b"], "z") == ["a", "b"]


def test_apurar_grupo_vence_quando_impostor_unico_mais_votado():
    votos = {"a": "imp", "b": "imp", "c": "a"}
    assert rules.apurar_votacao(votos, "imp") == Vencedor.GRUPO


def test_apurar_impostor_vence_em_empate():
    votos = {"a": "imp", "b": "c"}  # empate 1x1 no topo
    assert rules.apurar_votacao(votos, "imp") == Vencedor.IMPOSTOR


def test_apurar_impostor_vence_quando_grupo_erra():
    votos = {"a": "b", "b": "c", "c": "b"}  # ninguém votou no impostor
    assert rules.apurar_votacao(votos, "imp") == Vencedor.IMPOSTOR


def test_apurar_sem_votos_impostor_vence():
    assert rules.apurar_votacao({}, "imp") == Vencedor.IMPOSTOR
