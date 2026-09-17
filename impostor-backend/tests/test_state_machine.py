import pytest

from app.domain.models import GameStatus
from app.domain import state_machine as sm


def test_fluxo_feliz_completo():
    st = GameStatus.LOBBY
    st = sm.proximo_estado(st, "iniciar")
    assert st == GameStatus.EM_RODADA
    st = sm.proximo_estado(st, "abrir_votacao")
    assert st == GameStatus.VOTACAO
    st = sm.proximo_estado(st, "revelar")
    assert st == GameStatus.RESULTADO
    st = sm.proximo_estado(st, "nova_rodada")
    assert st == GameStatus.LOBBY


def test_transicao_invalida_levanta():
    with pytest.raises(sm.TransicaoInvalida):
        sm.proximo_estado(GameStatus.LOBBY, "revelar")


def test_encerrar_a_partir_de_qualquer_estado_ativo():
    for st in (GameStatus.LOBBY, GameStatus.EM_RODADA, GameStatus.VOTACAO, GameStatus.RESULTADO):
        assert sm.pode_transicionar(st, "encerrar")


def test_encerrada_e_terminal():
    assert not sm.pode_transicionar(GameStatus.ENCERRADA, "iniciar")
    assert not sm.pode_transicionar(GameStatus.ENCERRADA, "nova_rodada")


def test_pode_transicionar_bool():
    assert sm.pode_transicionar(GameStatus.VOTACAO, "revelar") is True
    assert sm.pode_transicionar(GameStatus.VOTACAO, "iniciar") is False
