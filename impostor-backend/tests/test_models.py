import pytest
from pydantic import ValidationError

from app.domain.models import PlayerModel, SessionModel


def test_apelido_sanitiza_html():
    p = PlayerModel(id="1", apelido="  <b>Kaio</b> ")
    assert "<" not in p.apelido and ">" not in p.apelido
    assert p.apelido == "bKaio/b"


def test_apelido_vazio_invalido():
    with pytest.raises(ValidationError):
        PlayerModel(id="1", apelido="")


def test_resumo_publico_nao_vaza_segredos():
    s = SessionModel(codigo="ABCD", host_id="h1", palavra_secreta="pizza", impostor_id="h1")
    pub = s.resumo_publico()
    assert "palavra_secreta" not in pub
    assert "impostor_id" not in pub
    assert pub["codigo"] == "ABCD"
