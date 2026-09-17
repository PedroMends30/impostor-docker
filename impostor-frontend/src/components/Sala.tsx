import { useCallback } from "react";
import * as api from "../lib/api";
import type { Sessao } from "../lib/session";
import { useJogo } from "../hooks/useJogo";
import { useToast } from "../ui/Toasts";
import Lobby from "./Lobby";
import Rodada from "./Rodada";
import Votacao from "./Votacao";
import Resultado from "./Resultado";
import Encerrada from "./Encerrada";

type Props = { sessao: Sessao; onSair: () => void };

export default function Sala({ sessao, onSair }: Props) {
  const toast = useToast();
  const jogo = useJogo(sessao.codigo, sessao.token, sessao.playerId);
  const souHost = jogo.hostId === sessao.playerId;

  const nome = useCallback(
    (id: string | null) => {
      if (!id) return "—";
      const j = jogo.jogadores.find((p) => p.id === id);
      return j ? j.apelido : "jogador";
    },
    [jogo.jogadores],
  );

  const comando = useCallback(
    async (fn: () => Promise<unknown>, rotuloErro: string) => {
      try {
        await fn();
      } catch (e) {
        if (e instanceof api.ApiError) {
          if (e.status === 401) {
            toast("Sua sessão expirou. Volte a entrar.", "erro");
            return onSair();
          }
          if (e.status === 403) return toast("Só o host pode fazer isso.", "erro");
          toast(String(e.detail), "erro");
        } else {
          toast(rotuloErro, "erro");
        }
      }
    },
    [toast, onSair],
  );

  const iniciar = () =>
    comando(() => api.iniciar(sessao.codigo, sessao.token), "Não deu para iniciar.");
  const abrirVotacao = () =>
    comando(() => api.abrirVotacao(sessao.codigo, sessao.token), "Não deu para abrir a votação.");
  const revelar = () =>
    comando(() => api.revelar(sessao.codigo, sessao.token), "Não deu para revelar.");
  const novaRodada = () =>
    comando(() => api.novaRodada(sessao.codigo, sessao.token), "Não deu para reiniciar.");

  const votar = async (alvoId: string) => {
    const anterior = jogo.meuVoto;
    jogo.setMeuVoto(alvoId);
    try {
      await api.votar(sessao.codigo, alvoId, sessao.token);
    } catch (e) {
      jogo.setMeuVoto(anterior);
      if (e instanceof api.ApiError) toast(String(e.detail), "erro");
      else toast("Não deu para registrar o voto.", "erro");
    }
  };

  if (jogo.erroFatal) {
    return (
      <main className="tela tela--centro">
        <div className="cartao cartao--aviso">
          <h2 className="titulo-secao">{jogo.erroFatal}</h2>
          <button className="botao botao--primario" onClick={onSair}>
            Voltar ao início
          </button>
        </div>
      </main>
    );
  }

  return (
    <main className="tela">
      <header className="barra">
        <div className="barra__codigo">
          <span className="barra__rotulo">Sala</span>
          <strong className="barra__valor">{sessao.codigo}</strong>
        </div>
        <div className="barra__acoes">
          <span
            className={`conexao ${jogo.socketConectado ? "conexao--on" : "conexao--off"}`}
            title={jogo.socketConectado ? "Conectado" : "Reconectando…"}
          >
            {jogo.socketConectado ? "ao vivo" : "reconectando"}
          </span>
          <button className="botao botao--fantasma" onClick={onSair}>
            Sair
          </button>
        </div>
      </header>

      {jogo.status === "LOBBY" && (
        <Lobby
          codigo={sessao.codigo}
          jogadores={jogo.jogadores}
          meuId={sessao.playerId}
          souHost={souHost}
          categoria={jogo.categoria}
          onIniciar={iniciar}
          onAtualizar={jogo.resync}
        />
      )}

      {jogo.status === "EM_RODADA" && (
        <Rodada
          papel={jogo.papel}
          papelPerdido={jogo.papelPerdido}
          rodada={jogo.rodada}
          ordem={jogo.ordem}
          quemComeca={jogo.jogadorQueComeca}
          nome={nome}
          souHost={souHost}
          onAbrirVotacao={abrirVotacao}
        />
      )}

      {jogo.status === "VOTACAO" && (
        <Votacao
          jogadores={jogo.jogadores}
          meuId={sessao.playerId}
          meuVoto={jogo.meuVoto}
          progresso={jogo.voteProgress}
          souHost={souHost}
          onVotar={votar}
          onRevelar={revelar}
        />
      )}

      {jogo.status === "RESULTADO" && jogo.resultado && (
        <Resultado
          resultado={jogo.resultado}
          nome={nome}
          souHost={souHost}
          onNovaRodada={novaRodada}
        />
      )}

      {jogo.status === "ENCERRADA" && <Encerrada onSair={onSair} />}
    </main>
  );
}
