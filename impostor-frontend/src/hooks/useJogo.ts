import { useEffect, useRef, useState, useCallback } from "react";
import type { Socket } from "socket.io-client";
import * as api from "../lib/api";
import { conectar } from "../lib/socket";
import type { GameStartedEvt, ResultsEvt } from "../lib/socket";
import { salvarPapel, lerPapel, limparPapel } from "../lib/session";

export type Status = "LOBBY" | "EM_RODADA" | "VOTACAO" | "RESULTADO" | "ENCERRADA";

export type Papel = {
  eh_impostor: boolean;
  palavra: string | null;
  dica: string | null;
};
export type VoteProgress = { recebidos: number; total: number };

export type EstadoJogo = {
  status: Status;
  jogadores: api.JogadorPublico[];
  hostId: string;
  categoria: string | null;
  rodada: number;
  jogadorQueComeca: string | null;
  ordem: string[];
  papel: Papel | null;
  papelPerdido: boolean; // entrou tarde e não recebeu your_role nesta rodada
  resultado: ResultsEvt | null;
  voteProgress: VoteProgress | null;
  meuVoto: string | null;
  socketConectado: boolean;
  erroFatal: string | null;
  setMeuVoto: (alvo: string | null) => void;
  resync: () => void;
};

/**
 * Fonte da verdade da fase é o campo `status`. O hook mantém uma cópia local do
 * estado e a atualiza a cada evento; em dúvida/reconexão, faz GET /sessoes.
 */
export function useJogo(codigo: string, token: string, playerId: string): EstadoJogo {
  const [status, setStatus] = useState<Status>("LOBBY");
  const [jogadores, setJogadores] = useState<api.JogadorPublico[]>([]);
  const [hostId, setHostId] = useState("");
  const [categoria, setCategoria] = useState<string | null>(null);
  const [rodada, setRodada] = useState(0);
  const [jogadorQueComeca, setJogadorQueComeca] = useState<string | null>(null);
  const [ordem, setOrdem] = useState<string[]>([]);
  const [papel, setPapel] = useState<Papel | null>(null);
  const [papelPerdido, setPapelPerdido] = useState(false);
  const [resultado, setResultado] = useState<ResultsEvt | null>(null);
  const [voteProgress, setVoteProgress] = useState<VoteProgress | null>(null);
  const [meuVoto, setMeuVoto] = useState<string | null>(null);
  const [socketConectado, setSocketConectado] = useState(false);
  const [erroFatal, setErroFatal] = useState<string | null>(null);

  const sockRef = useRef<Socket | null>(null);
  const rodadaRef = useRef(0);

  const aplicarEstado = useCallback(
    (e: api.EstadoResp) => {
      setStatus(e.status as Status);
      setJogadores(e.jogadores);
      setHostId(e.host_id);
      setCategoria(e.categoria);
      setRodada(e.rodada);
      rodadaRef.current = e.rodada;
      setJogadorQueComeca(e.jogador_que_comeca_id);

      // Restaura o papel cacheado se ainda for a mesma rodada em andamento.
      if (e.status === "EM_RODADA" || e.status === "VOTACAO") {
        const cache = lerPapel();
        if (cache && cache.rodada === e.rodada) {
          setPapel({
            eh_impostor: cache.eh_impostor,
            palavra: cache.palavra,
            dica: cache.dica,
          });
          setPapelPerdido(false);
        } else {
          setPapelPerdido(true); // provável join tardio: sem papel desta rodada
        }
      }
    },
    [],
  );

  const resync = useCallback(() => {
    api
      .estado(codigo)
      .then(aplicarEstado)
      .catch((err) => {
        if (err instanceof api.ApiError && (err.status === 404 || err.status === 401)) {
          setErroFatal(
            err.status === 404 ? "Esta sala não existe mais." : "Sua sessão expirou.",
          );
        }
      });
  }, [codigo, aplicarEstado]);

  useEffect(() => {
    let vivo = true;

    api
      .estado(codigo)
      .then((e) => {
        if (vivo) aplicarEstado(e);
      })
      .catch((err) => {
        if (!vivo) return;
        if (err instanceof api.ApiError && (err.status === 404 || err.status === 401)) {
          setErroFatal(
            err.status === 404 ? "Esta sala não existe mais." : "Sua sessão expirou.",
          );
        }
      });
  
    const socket = conectar(token, {
      onConnect: () => setSocketConectado(true),
      onDisconnect: () => setSocketConectado(false),
      onJoinAck: (ack) => {
        if (!ack.ok) setErroFatal("Não foi possível autenticar nesta sala.");
      },

      onPlayerJoined: (p) =>
        setJogadores((js) => {
          const i = js.findIndex((j) => j.id === p.id);
          if (i === -1) return [...js, p];
          const copia = js.slice();
          copia[i] = p; // atualiza conectado/is_host ao reconectar
          return copia;
        }),

      onPlayerLeft: (p) => setJogadores((js) => js.filter((j) => j.id !== p.id)),

      onGameStarted: (p: GameStartedEvt) => {
        rodadaRef.current = p.rodada;
        setRodada(p.rodada);
        setJogadorQueComeca(p.quem_comeca_id);
        setOrdem(p.ordem);
        setResultado(null);
        setMeuVoto(null);
        setVoteProgress(null);
        setPapelPerdido(false); // your_role deve chegar em seguida
        setStatus("EM_RODADA");
      },

      onYourRole: (p) => {
        const papelCompleto: Papel = {
          eh_impostor: p.eh_impostor,
          palavra: p.palavra,
          dica: p.dica ?? null,
        };
        setPapel(papelCompleto);
        setPapelPerdido(false);
        salvarPapel({ rodada: rodadaRef.current, ...papelCompleto });
      },

      onVote: (p) =>
        setVoteProgress({ recebidos: p.votos_recebidos, total: p.total_jogadores }),

      onResults: (r) => {
        setResultado(r);
        setStatus("RESULTADO");
        limparPapel(); // o segredo agora é público
      },

      // round_reset é reaproveitado em duas transições. Decida pelo status.
      onRoundReset: (p) => {
        rodadaRef.current = p.rodada;
        setRodada(p.rodada);
        setJogadorQueComeca(p.jogador_que_comeca_id);
        setStatus(p.status as Status);
        if (p.status === "VOTACAO") {
          setMeuVoto(null);
          setVoteProgress(null);
        } else if (p.status === "LOBBY") {
          setPapel(null);
          setPapelPerdido(false);
          setResultado(null);
          setMeuVoto(null);
          setVoteProgress(null);
          setOrdem([]);
          limparPapel();
        }
      },

      onSessionClosed: () => setStatus("ENCERRADA"),
    });

    sockRef.current = socket;
    return () => {
      vivo = false;
      socket.disconnect();
      sockRef.current = null;
    };
  }, [codigo, token, playerId, aplicarEstado]);

  return {
    status,
    jogadores,
    hostId,
    categoria,
    rodada,
    jogadorQueComeca,
    ordem,
    papel,
    papelPerdido,
    resultado,
    voteProgress,
    meuVoto,
    socketConectado,
    erroFatal,
    setMeuVoto,
    resync,
  };
}
