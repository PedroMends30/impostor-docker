"""
Causa #1 (confirmada em sockets.py): join_room NÃO reemite your_role.
your_role é per-socket e irrecuperável via REST — reconnect/late-join perdem a role.
Hermético: sem Redis. Stub de autenticar_token + repo fake + sio fake.
"""
import pytest
from unittest.mock import AsyncMock

from app.api.sockets import join_room
from app.domain.models import GameStatus, PlayerModel, SessionModel

SID, CODE, PID = "socket-abc-123", "SALA42", "p1"


def _field(p, name):
    return p.get(name) if isinstance(p, dict) else getattr(p, name)


def _your_role_calls(emit_mock):
    out = []
    for call in emit_mock.await_args_list:
        args, kwargs = call.args, call.kwargs
        if args and args[0] == "your_role":
            payload = args[1] if len(args) > 1 else kwargs.get("data")
            target = kwargs.get("room", kwargs.get("to"))  # broadcast usa room=
            out.append((payload, target))
    return out


@pytest.fixture
def seed(monkeypatch):
    """Semeia sessão + jogador direto no repo fake (sem rodar iniciar_rodada)."""
    def _seed(*, ativo: bool, eh_impostor: bool = False):
        jogador = PlayerModel(
            id=PID, apelido="Ana", conectado=True, socket_id=None, is_host=True
        )
        sessao = SessionModel(
            codigo=CODE,
            host_id=PID,
            status=GameStatus.EM_RODADA if ativo else GameStatus.LOBBY,
            impostor_id=(PID if eh_impostor else "outro") if ativo else None,
            palavra_secreta="girafa" if ativo else None,
        )

        async def fake_auth(_token):
            return CODE, jogador

        class FakeRepo:
            async def salvar_jogador(self, *a, **k):
                return None
            async def get_sessao(self, _c):      # espelha o nome usado no fix
                return sessao

        fake_sio = AsyncMock()  # emit/enter_room/save_session viram AsyncMock

        monkeypatch.setattr("app.api.sockets.autenticar_token", fake_auth)
        monkeypatch.setattr("app.api.sockets.SessionRepository", lambda: FakeRepo())
        monkeypatch.setattr("app.api.sockets.sio", fake_sio, raising=False)
        monkeypatch.setattr("app.api.broadcast.sio", fake_sio, raising=False)
        monkeypatch.setattr("app.api.sockets.broadcast.player_joined", AsyncMock())
        # desacopla do conteúdo real do wordbank (só existe após o fix importar dica_de)
        monkeypatch.setattr("app.api.sockets.dica_de", lambda _w: "dica-teste", raising=False)
        return fake_sio.emit
    return _seed


class TestReemissaoRoleNoJoinRoom:

    async def test_reemite_your_role_quando_jogo_ativo(self, seed):
        emit = seed(ativo=True)
        await join_room(SID, {"session_token": "t"})
        assert len(_your_role_calls(emit)) == 1

    async def test_your_role_vai_apenas_para_o_socket_dono(self, seed):
        emit = seed(ativo=True)
        await join_room(SID, {"session_token": "t"})
        _, target = _your_role_calls(emit)[0]
        assert target == SID  # room=sid, nunca broadcast

    async def test_nao_reemite_no_lobby(self, seed):
        emit = seed(ativo=False)
        await join_room(SID, {"session_token": "t"})
        assert _your_role_calls(emit) == []

    async def test_payload_do_impostor_inclui_dica(self, seed):
        emit = seed(ativo=True, eh_impostor=True)
        await join_room(SID, {"session_token": "t"})
        payload, _ = _your_role_calls(emit)[0]
        assert _field(payload, "eh_impostor") is True
        assert _field(payload, "dica")