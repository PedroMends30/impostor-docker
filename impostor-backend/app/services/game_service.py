"""Orquestração do jogo: liga regras puras (domain) à persistência (infra) e
ao transporte (broadcast). Mantém rest.py e sockets.py finos.
"""
from __future__ import annotations

from app.api import broadcast
from app.config import settings
from app.domain import rules
from app.domain.models import (
    GameStartedPayload,
    GameStatus,
    PlayerModel,
    RoundResult,
    SessionModel,
    VoteProgressPayload,
    YourRolePayload,
)
from app.domain.state_machine import proximo_estado
from app.domain.wordbank import palavras_de
from app.infra.repository import SessionRepository
from app.domain.wordbank import palavras_de, dica_de

class RegraDeNegocio(Exception):
    """Erro de regra de jogo (mapeado para HTTP 409 na camada REST)."""


class GameService:
    def __init__(self, repo: SessionRepository | None = None) -> None:
        self.repo = repo or SessionRepository()

    # ---- criação e entrada --------------------------------------------- #
    async def criar_sessao(self, apelido: str, categoria: str | None) -> tuple[SessionModel, PlayerModel, str]:
        codigo = await self.repo.gerar_codigo_unico()
        host_id = self.repo.novo_player_id()
        sessao = SessionModel(codigo=codigo, host_id=host_id, categoria=categoria)
        host = PlayerModel(id=host_id, apelido=apelido, is_host=True)
        await self.repo.salvar_sessao(sessao)
        await self.repo.salvar_jogador(codigo, host)
        token = await self.repo.criar_token(codigo, host_id)
        return sessao, host, token

    async def entrar(self, sessao: SessionModel, apelido: str) -> tuple[PlayerModel, str]:
        player_id = self.repo.novo_player_id()
        jogador = PlayerModel(id=player_id, apelido=apelido)
        await self.repo.salvar_jogador(sessao.codigo, jogador)
        token = await self.repo.criar_token(sessao.codigo, player_id)
        await broadcast.player_joined(sessao.codigo, jogador)
        return jogador, token

    # ---- iniciar rodada (sorteio) -------------------------------------- #
    async def iniciar_rodada(self, sessao: SessionModel) -> SessionModel:
        jogadores = await self.repo.listar_jogadores(sessao.codigo)
        conectados = [p for p in jogadores if p.conectado] or jogadores
        if len(conectados) < settings.min_jogadores:
            raise RegraDeNegocio(
                f"mínimo de {settings.min_jogadores} jogadores para iniciar"
            )

        ids = [p.id for p in conectados]
        historico = await self.repo.get_historico(sessao.codigo)
        impostores_recentes = [r.impostor_id for r in historico]
        palavras_usadas = [r.palavra for r in historico]
        ultimo_comeca = historico[-1].quem_comecou_id if historico else None

        impostor_id = rules.sortear_impostor(
            ids, impostores_recentes, janela=settings.janela_nao_repetir_impostor
        )
        palavra = rules.sortear_palavra(palavras_de(sessao.categoria), palavras_usadas)
        dica = dica_de(palavra)          # <-- NOVO
        quem_comeca = rules.sortear_quem_comeca(ids, ultimo_comeca)
        ordem = rules.ordem_de_fala(ids, quem_comeca)

        sessao.status = proximo_estado(sessao.status, "iniciar")
        sessao.impostor_id = impostor_id
        sessao.palavra_secreta = palavra
        sessao.jogador_que_comeca_id = quem_comeca
        sessao.rodada += 1
        await self.repo.salvar_sessao(sessao)
        await self.repo.resetar_votos(sessao.codigo)

        # papel privado por jogador (só para quem tem socket ativo)
        for p in conectados:
            if not p.socket_id:
                continue
            eh_impostor = p.id == impostor_id
            await broadcast.enviar_papel(
                p.socket_id,
                YourRolePayload(
                    eh_impostor=eh_impostor,
                    palavra=None if eh_impostor else palavra,
                    dica=dica if eh_impostor else None,   # <-- NOVO
                ),
            )

        await broadcast.game_started(
            sessao.codigo,
            GameStartedPayload(rodada=sessao.rodada, quem_comeca_id=quem_comeca, ordem=ordem),
        )
        return sessao

    async def abrir_votacao(self, sessao: SessionModel) -> SessionModel:
        sessao.status = proximo_estado(sessao.status, "abrir_votacao")
        await self.repo.salvar_sessao(sessao)
        await broadcast.round_reset(sessao.codigo, sessao)  # sinaliza fase de voto
        return sessao

    # ---- votação -------------------------------------------------------- #
    async def votar(self, sessao: SessionModel, votante: PlayerModel, alvo_id: str) -> None:
        if sessao.status != GameStatus.VOTACAO:
            raise RegraDeNegocio("votação não está aberta")
        alvo = await self.repo.get_jogador(sessao.codigo, alvo_id)
        if not alvo:
            raise RegraDeNegocio("alvo do voto não existe na sessão")

        votante.voto = alvo_id
        await self.repo.salvar_jogador(sessao.codigo, votante)

        jogadores = await self.repo.listar_jogadores(sessao.codigo)
        elegiveis = [p for p in jogadores if p.conectado] or jogadores
        votaram = [p for p in elegiveis if p.voto is not None]
        await broadcast.vote_progress(
            sessao.codigo,
            VoteProgressPayload(votos_recebidos=len(votaram), total_jogadores=len(elegiveis)),
        )
        if len(votaram) >= len(elegiveis):
            await self.revelar(sessao)  # auto-revela quando todos votaram

    # ---- revelar -------------------------------------------------------- #
    async def revelar(self, sessao: SessionModel) -> RoundResult:
        if sessao.status != GameStatus.VOTACAO:
            raise RegraDeNegocio("nada para revelar fora da fase de votação")
        jogadores = await self.repo.listar_jogadores(sessao.codigo)
        votos = {p.id: p.voto for p in jogadores if p.voto is not None}
        vencedor = rules.apurar_votacao(votos, sessao.impostor_id or "")

        resultado = RoundResult(
            rodada=sessao.rodada,
            impostor_id=sessao.impostor_id or "",
            palavra=sessao.palavra_secreta or "",
            quem_comecou_id=sessao.jogador_que_comeca_id or "",
            votos=votos,
            vencedor=vencedor,
        )
        sessao.status = proximo_estado(sessao.status, "revelar")
        await self.repo.salvar_sessao(sessao)
        await self.repo.append_historico(sessao.codigo, resultado)
        await broadcast.results_revealed(sessao.codigo, resultado)
        return resultado

    # ---- nova rodada / encerrar ---------------------------------------- #
    async def nova_rodada(self, sessao: SessionModel) -> SessionModel:
        sessao.status = proximo_estado(sessao.status, "nova_rodada")
        sessao.impostor_id = None
        sessao.palavra_secreta = None
        sessao.jogador_que_comeca_id = None
        await self.repo.salvar_sessao(sessao)
        await self.repo.resetar_votos(sessao.codigo)
        await broadcast.round_reset(sessao.codigo, sessao)
        return sessao

    async def encerrar(self, sessao: SessionModel) -> None:
        sessao.status = proximo_estado(sessao.status, "encerrar")
        await self.repo.salvar_sessao(sessao)
        await broadcast.session_closed(sessao.codigo)
