# Manual de Integração — Impostor Game API (para SPA)

Contrato para consumir o backend (FastAPI + Socket.io) a partir de qualquer SPA
hospedada em qualquer lugar (Vercel, Netlify, Render static, GitHub Pages…).
Tudo aqui reflete o backend implementado; os payloads batem 1:1 com o código.

---

## 0. Modelo mental (leia primeiro)

- **REST = comandos** que mudam estado. A resposta só confirma que o comando
  foi aceito (não traz "o que aconteceu para todos").
- **WebSocket = propagação.** O resultado de cada comando chega a todos os
  clientes da sala via eventos Socket.io.
- **Fonte da verdade da fase** é o campo `status`. O cliente mantém uma cópia
  local do estado da sessão e atualiza a cada evento; em dúvida/reconexão, faz
  `GET /sessoes/{codigo}` para ressincronizar.
- **Autenticação** é um `session_token` opaco, entregue no `POST /sessoes` e no
  `/entrar`. Vai no header `X-Session-Token` (REST) e no payload do `join_room`
  (WS). Não é conta persistente — é identidade amarrada a `player_id + codigo`.

---

## 1. Pré-requisitos e setup

### 1.1 Versão do cliente Socket.io (crítico)

O backend usa `python-socketio` 5.x (protocolo Socket.IO v5 / Engine.IO v4).
No frontend, use **`socket.io-client@4`**. Versões 2.x/3.x **não** conectam.

```bash
npm i socket.io-client@^4
```

### 1.2 Variável de ambiente

Aponte para a URL do backend (host persistente — Render/Fly/Railway). Ex. Vite:

```
# .env
VITE_API_URL=https://impostor-backend.onrender.com
```

### 1.3 CORS e HTTPS (onde a maioria trava)

- O backend só aceita a origem da sua SPA se ela estiver em `CORS_ORIGINS`.
  Em produção, defina no backend: `CORS_ORIGINS=https://sua-spa.vercel.app`
  (o padrão `*` serve só para dev).
- Se a SPA estiver em **https**, a `VITE_API_URL` **precisa** ser https — o
  Socket.io usa `wss://` automaticamente a partir do esquema da URL. Backend em
  http + SPA em https = mixed content bloqueado pelo navegador.

---

## 2. Contrato REST

Base: `{VITE_API_URL}`. Prefixo dos recursos: `/sessoes`.
Auth = precisa do header `X-Session-Token`.

| Método | Rota | Auth | Body | Resposta (2xx) |
|---|---|---|---|---|
| POST | `/sessoes` | — | `{ apelido, categoria? }` | `201 { codigo, player_id, session_token, is_host:true }` |
| POST | `/sessoes/{codigo}/entrar` | — | `{ apelido }` | `201 { codigo, player_id, session_token, is_host:false }` |
| GET | `/sessoes/{codigo}` | — | — | `200 { codigo, status, host_id, categoria, rodada, jogador_que_comeca_id, jogadores:[{id,apelido,is_host,conectado}] }` |
| POST | `/sessoes/{codigo}/iniciar` | host | — | `200 { status:"EM_RODADA", rodada }` |
| POST | `/sessoes/{codigo}/votacao` | host | — | `200 { status:"VOTACAO" }` |
| POST | `/sessoes/{codigo}/votar` | jogador | `{ alvo_id }` | `200 { ok:true }` |
| POST | `/sessoes/{codigo}/revelar` | host | — | `200 { status:"RESULTADO", vencedor }` |
| POST | `/sessoes/{codigo}/nova-rodada` | host | — | `200 { status:"LOBBY" }` |
| DELETE | `/sessoes/{codigo}/sair` | jogador | — | `200 { ok:true }` |
| GET | `/health` | — | — | `200 { status:"ok" }` |

`categoria` é opcional; valores válidos: `comidas`, `filmes`, `profissoes`,
`lugares`, `animais`. Sem categoria, o sorteio usa o banco inteiro.

### Códigos de erro (mapeie na UX)

| Status | Significado | Ação típica no cliente |
|---|---|---|
| 401 | token ausente/inválido/expirado | forçar re-entrada na sessão |
| 403 | não é host, ou token de outra sessão | esconder controles de host |
| 404 | sessão não existe | tela "código inválido" |
| 409 | transição/regra inválida (min. 3 jogadores, votação fechada, fase errada) | toast explicando o porquê (vem em `detail`) |
| 422 | payload malformado (validação Pydantic) | erro de formulário |

Corpo de erro do FastAPI: `{ "detail": "<mensagem ou lista>" }`.

---

## 3. Contrato WebSocket (Socket.io)

Conexão: `io(VITE_API_URL)` — path padrão `/socket.io`. Conexão é **anônima**;
a identidade se confirma no `join_room`.

### Cliente → Servidor (com ack de callback)

| Evento | Payload | Ack |
|---|---|---|
| `join_room` | `{ session_token }` | `{ ok:true, codigo, player_id }` ou `{ ok:false, erro }` |
| `leave_room` | `{}` | `{ ok:true }` |

### Servidor → Sala (broadcast)

| Evento | Payload | Quando |
|---|---|---|
| `player_joined` | `{ id, apelido, is_host, conectado }` | alguém entra/reconecta |
| `player_left` | `{ id }` | alguém sai |
| `game_started` | `{ rodada, quem_comeca_id, ordem:[id…] }` | host inicia (**sem** a palavra) |
| `vote_submitted` | `{ votos_recebidos, total_jogadores }` | a cada voto (só contagem) |
| `results_revealed` | `{ impostor_id, palavra, votos:{votanteId:alvoId}, vencedor }` | revelação |
| `round_reset` | `{ codigo, status, host_id, categoria, rodada, jogador_que_comeca_id }` | abertura de votação **e** nova rodada |
| `session_closed` | `{ codigo }` | host encerra |

> `round_reset` é reaproveitado em duas transições (abrir votação e nova
> rodada). **Não** infira a fase pelo nome do evento — leia o campo `status`
> do payload. Essa é a regra geral: o cliente decide o que renderizar pelo
> `status`, não pelo evento que chegou.

### Servidor → Socket específico (privado)

| Evento | Payload | Observação |
|---|---|---|
| `your_role` | `{ eh_impostor:boolean, palavra:string\|null }` | `palavra` é `null` quando `eh_impostor=true` |

`your_role` é emitido **só** para o socket do dono do papel — é o que impede
inspecionar o tráfego alheio para descobrir a palavra/impostor.

---

## 4. Restrição operacional crítica

`your_role` é emitido **no instante do `iniciar`**, e só para jogadores que já
têm socket associado (ou seja, que já fizeram `join_room`). Consequências para
o cliente:

1. **Conecte o socket e emita `join_room` ANTES de o host iniciar a rodada.**
   Um jogador que só abre o socket depois do `iniciar` não recebe seu papel.
2. `your_role` **não** é recuperável por REST (o segredo nunca é exposto no
   `GET /sessoes`). Se o jogador perder esse evento, ele fica sem a palavra até
   a próxima rodada.

**Mitigação recomendada no backend** (1 ajuste, se quiser robustez a
join tardio): no handler `join_room`, se `status ∈ {EM_RODADA, VOTACAO}`,
reenviar `your_role` para aquele socket. Enquanto não fizer isso, trate a regra
1 como invariante de UX: só habilite o botão "Iniciar" do host quando todos os
jogadores esperados estiverem com `conectado:true`.

---

## 5. Máquina de estados vista pelo cliente

```
LOBBY ──iniciar──▶ EM_RODADA ──votacao──▶ VOTACAO ──revelar──▶ RESULTADO ──nova-rodada──▶ LOBBY
                                                                                    (encerrar → ENCERRADA)
```

| `status` | O que renderizar | Ações disponíveis |
|---|---|---|
| `LOBBY` | lista de jogadores em tempo real | host: **Iniciar** (≥3 jogadores) |
| `EM_RODADA` | seu papel (`your_role`), ordem de fala, quem começa | host: **Abrir votação** |
| `VOTACAO` | botões para votar em cada jogador; barra `votos_recebidos/total` | todos: **Votar**; host: **Revelar** |
| `RESULTADO` | impostor, palavra, mapa de votos, vencedor | host: **Nova rodada** |
| `ENCERRADA` | tela de fim | — |

---

## 6. Fluxo canônico (sequência)

**Host**
1. `POST /sessoes {apelido, categoria}` → guarda `codigo`, `player_id`, `session_token`.
2. Conecta socket → no `connect`, emite `join_room {session_token}`.
3. Compartilha o `codigo` (verbal ou link `?c=CODIGO`).
4. Quando todos estão `conectado:true`: `POST /iniciar`.
5. Depois das dicas (fora do app): `POST /votacao`.
6. Após os votos (ou para forçar): `POST /revelar`.
7. `POST /nova-rodada` para repetir.

**Convidado**
1. `POST /sessoes/{codigo}/entrar {apelido}` → guarda token/player_id.
2. Conecta socket → `join_room {session_token}`.
3. Recebe `your_role` no `iniciar`; vota em `VOTACAO`.

---

## 7. Persistência e reconexão

Persista **`session_token`, `codigo`, `player_id`** em `localStorage`. Isso é o
"login implícito": ao dar refresh ou cair o wifi, o cliente reconecta e reemite
`join_room` com o mesmo token — o servidor reassocia o novo `socket_id` ao
jogador existente, **sem perder** voto/papel já sorteados.

O `socket.io-client` reconecta sozinho. O truque é colocar o `join_room` dentro
do handler de `connect` (que dispara também em cada reconexão), não uma única
vez após o primeiro connect.

---

## 8. Cliente de referência (TypeScript, framework-agnóstico)

Dois módulos: `api.ts` (REST) e `socket.ts` (WS). Funcionam em React, Vue,
Svelte ou vanilla.

### `session.ts` — persistência

```ts
const K = "impostor_sessao";
export type Sessao = { codigo: string; playerId: string; token: string; isHost: boolean };

export const salvarSessao = (s: Sessao) => localStorage.setItem(K, JSON.stringify(s));
export const lerSessao = (): Sessao | null => {
  const raw = localStorage.getItem(K);
  return raw ? (JSON.parse(raw) as Sessao) : null;
};
export const limparSessao = () => localStorage.removeItem(K);
```

### `api.ts` — REST

```ts
const BASE = import.meta.env.VITE_API_URL as string;

class ApiError extends Error {
  constructor(public status: number, public detail: unknown) {
    super(typeof detail === "string" ? detail : "erro na API");
  }
}

async function req<T>(path: string, init: RequestInit = {}, token?: string): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers["X-Session-Token"] = token;
  const res = await fetch(`${BASE}${path}`, { ...init, headers: { ...headers, ...init.headers } });
  const body = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(res.status, (body as any)?.detail ?? res.statusText);
  return body as T;
}

export type CriarResp = { codigo: string; player_id: string; session_token: string; is_host: boolean };

export const criarSessao = (apelido: string, categoria?: string) =>
  req<CriarResp>("/sessoes", { method: "POST", body: JSON.stringify({ apelido, categoria }) });

export const entrar = (codigo: string, apelido: string) =>
  req<CriarResp>(`/sessoes/${codigo}/entrar`, { method: "POST", body: JSON.stringify({ apelido }) });

export const estado = (codigo: string) =>
  req<any>(`/sessoes/${codigo}`, { method: "GET" });

export const iniciar = (codigo: string, token: string) =>
  req<{ status: string; rodada: number }>(`/sessoes/${codigo}/iniciar`, { method: "POST" }, token);

export const abrirVotacao = (codigo: string, token: string) =>
  req<{ status: string }>(`/sessoes/${codigo}/votacao`, { method: "POST" }, token);

export const votar = (codigo: string, alvoId: string, token: string) =>
  req<{ ok: true }>(`/sessoes/${codigo}/votar`, { method: "POST", body: JSON.stringify({ alvo_id: alvoId }) }, token);

export const revelar = (codigo: string, token: string) =>
  req<{ status: string; vencedor: string }>(`/sessoes/${codigo}/revelar`, { method: "POST" }, token);

export const novaRodada = (codigo: string, token: string) =>
  req<{ status: string }>(`/sessoes/${codigo}/nova-rodada`, { method: "POST" }, token);

export const sair = (codigo: string, token: string) =>
  req<{ ok: true }>(`/sessoes/${codigo}/sair`, { method: "DELETE" }, token);

export { ApiError };
```

### `socket.ts` — WebSocket

```ts
import { io, Socket } from "socket.io-client";

const BASE = import.meta.env.VITE_API_URL as string;

export type Handlers = {
  onPlayerJoined?: (p: { id: string; apelido: string; is_host: boolean; conectado: boolean }) => void;
  onPlayerLeft?: (p: { id: string }) => void;
  onGameStarted?: (p: { rodada: number; quem_comeca_id: string; ordem: string[] }) => void;
  onYourRole?: (p: { eh_impostor: boolean; palavra: string | null }) => void;
  onVote?: (p: { votos_recebidos: number; total_jogadores: number }) => void;
  onResults?: (p: { impostor_id: string; palavra: string; votos: Record<string, string>; vencedor: string }) => void;
  onRoundReset?: (p: { status: string; rodada: number; jogador_que_comeca_id: string | null }) => void;
  onSessionClosed?: (p: { codigo: string }) => void;
};

export function conectar(token: string, h: Handlers): Socket {
  const socket = io(BASE, { transports: ["websocket"] });

  // join_room dentro do connect => reautentica em toda reconexão
  socket.on("connect", () => {
    socket.emit("join_room", { session_token: token }, (ack: any) => {
      if (!ack?.ok) console.error("join_room falhou:", ack?.erro);
    });
  });

  socket.on("player_joined", (p) => h.onPlayerJoined?.(p));
  socket.on("player_left", (p) => h.onPlayerLeft?.(p));
  socket.on("game_started", (p) => h.onGameStarted?.(p));
  socket.on("your_role", (p) => h.onYourRole?.(p));           // privado
  socket.on("vote_submitted", (p) => h.onVote?.(p));
  socket.on("results_revealed", (p) => h.onResults?.(p));
  socket.on("round_reset", (p) => h.onRoundReset?.(p));       // leia p.status
  socket.on("session_closed", (p) => h.onSessionClosed?.(p));

  return socket;
}
```

### Exemplo React (hook mínimo)

```tsx
import { useEffect, useRef, useState } from "react";
import { conectar } from "./socket";
import * as api from "./api";
import { lerSessao, salvarSessao } from "./session";

export function useJogo(codigo: string, token: string) {
  const [status, setStatus] = useState("LOBBY");
  const [jogadores, setJogadores] = useState<any[]>([]);
  const [papel, setPapel] = useState<{ eh_impostor: boolean; palavra: string | null } | null>(null);
  const [resultado, setResultado] = useState<any>(null);
  const sockRef = useRef<ReturnType<typeof conectar> | null>(null);

  useEffect(() => {
    // ressincroniza o estado inicial (cobre refresh no meio da partida)
    api.estado(codigo).then((e) => {
      setStatus(e.status);
      setJogadores(e.jogadores);
    });

    const socket = conectar(token, {
      onPlayerJoined: (p) =>
        setJogadores((js) => (js.some((j) => j.id === p.id) ? js : [...js, p])),
      onPlayerLeft: (p) => setJogadores((js) => js.filter((j) => j.id !== p.id)),
      onGameStarted: () => setStatus("EM_RODADA"),
      onYourRole: (p) => setPapel(p),
      onResults: (r) => { setResultado(r); setStatus("RESULTADO"); },
      onRoundReset: (p) => setStatus(p.status),   // VOTACAO ou LOBBY
      onSessionClosed: () => setStatus("ENCERRADA"),
    });
    sockRef.current = socket;
    return () => { socket.disconnect(); };
  }, [codigo, token]);

  return { status, jogadores, papel, resultado };
}
```

Uso dos comandos (host): `await api.iniciar(codigo, token)`,
`await api.abrirVotacao(codigo, token)`, etc. — a UI reage aos eventos, não à
resposta REST.

---

## 9. Checklist de deploy da SPA

- [ ] `VITE_API_URL` apontando para o backend **https** persistente.
- [ ] Backend com `CORS_ORIGINS` = origem exata da SPA (não `*` em produção).
- [ ] `socket.io-client@4` instalado (protocolo v5).
- [ ] `session_token`/`codigo`/`player_id` persistidos em `localStorage`.
- [ ] `join_room` dentro do `connect` (sobrevive a reconexão).
- [ ] Botão "Iniciar" do host só habilita com todos `conectado:true` (por causa
      da regra da seção 4).
- [ ] UX de erro cobrindo 401/403/404/409/422.

---

## 10. Resumo dos "furos" a decidir

1. **Join tardio não recebe `your_role`** (seção 4) → ou você garante conexão
   antes do `iniciar` na UX, ou aplica o patch de reenvio no backend.
2. **`round_reset` sobrecarregado** em duas transições → cliente sempre decide
   pelo `status`, nunca pelo nome do evento.
3. **Empate na votação → impostor vence** (regra do backend) → se sua turma
   joga com revotação, alinhe frontend e a função `apurar_votacao` do backend.
