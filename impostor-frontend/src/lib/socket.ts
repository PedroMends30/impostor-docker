// WebSocket = propagação. Cada comando REST vira eventos Socket.io para a sala.
// join_room fica DENTRO do handler de connect => reautentica em toda reconexão.

import { io, type Socket } from "socket.io-client";

const BASE =
  (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") ??
  "http://localhost:8000";

export type JogadorEvt = {
  id: string;
  apelido: string;
  is_host: boolean;
  conectado: boolean;
};
export type GameStartedEvt = {
  rodada: number;
  quem_comeca_id: string;
  ordem: string[];
};
export type YourRoleEvt = {
  eh_impostor: boolean;
  palavra: string | null;
  // dica para o impostor (null/ausente para jogadores normais).
  dica?: string | null;
};
export type VoteEvt = { votos_recebidos: number; total_jogadores: number };
export type ResultsEvt = {
  impostor_id: string;
  palavra: string;
  votos: Record<string, string>;
  vencedor: "IMPOSTOR" | "GRUPO";
};
export type RoundResetEvt = {
  codigo: string;
  status: string;
  host_id: string;
  categoria: string | null;
  rodada: number;
  jogador_que_comeca_id: string | null;
};
export type JoinAck = { ok: boolean; codigo?: string; player_id?: string; erro?: string };

export type Handlers = {
  onConnect?: () => void;
  onDisconnect?: () => void;
  onJoinAck?: (ack: JoinAck) => void;
  onPlayerJoined?: (p: JogadorEvt) => void;
  onPlayerLeft?: (p: { id: string }) => void;
  onGameStarted?: (p: GameStartedEvt) => void;
  onYourRole?: (p: YourRoleEvt) => void;
  onVote?: (p: VoteEvt) => void;
  onResults?: (p: ResultsEvt) => void;
  onRoundReset?: (p: RoundResetEvt) => void;
  onSessionClosed?: (p: { codigo: string }) => void;
};

export function conectar(token: string, h: Handlers): Socket {
  // websocket + fallback de polling — robusto para dev local atrás de proxy.
  const socket = io(BASE, { transports: ["websocket", "polling"] });

  socket.on("connect", () => {
    h.onConnect?.();
    socket.emit("join_room", { session_token: token }, (ack: JoinAck) => {
      h.onJoinAck?.(ack ?? { ok: false, erro: "sem resposta do servidor" });
    });
  });

  socket.on("disconnect", () => h.onDisconnect?.());
  socket.on("player_joined", (p: JogadorEvt) => h.onPlayerJoined?.(p));
  socket.on("player_left", (p: { id: string }) => h.onPlayerLeft?.(p));
  socket.on("game_started", (p: GameStartedEvt) => h.onGameStarted?.(p));
  socket.on("your_role", (p: YourRoleEvt) => h.onYourRole?.(p)); // privado
  socket.on("vote_submitted", (p: VoteEvt) => h.onVote?.(p));
  socket.on("results_revealed", (p: ResultsEvt) => h.onResults?.(p));
  socket.on("round_reset", (p: RoundResetEvt) => h.onRoundReset?.(p)); // leia p.status
  socket.on("session_closed", (p: { codigo: string }) => h.onSessionClosed?.(p));

  return socket;
}
