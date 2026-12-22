import pytest
from pydantic import ValidationError

from app.domain.models import CriarSessaoPayload, EntrarPayload


@pytest.mark.parametrize("apelido", ["<>", "   ", "< >"])
def test_apelido_vazio_apos_limpeza_e_rejeitado(apelido):
    with pytest.raises(ValidationError):
        EntrarPayload(apelido=apelido)


def test_apelido_e_limpo():
    assert EntrarPayload(apelido=" <Ana> ").apelido == "Ana"


def test_categoria_inexistente_e_rejeitada():
    with pytest.raises(ValidationError):
        CriarSessaoPayload(apelido="Ana", categoria="xyz")


@pytest.mark.parametrize("categoria", [None, "animais"])
def test_categoria_valida_e_aceita(categoria):
    assert CriarSessaoPayload(apelido="Ana", categoria=categoria).categoria == categoria
