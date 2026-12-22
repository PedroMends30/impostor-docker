# Impostor — Frontend (SPA)

Frontend do jogo da palavra secreta. React + Vite + TypeScript, consumindo o
backend FastAPI + Socket.io descrito no manual de integração.

**Arquitetura:** este SPA é estático e vai para a **Vercel**. O backend
(WebSocket + Redis) roda em **outro host persistente** (Render/Fly/Railway) ou
localmente para teste. A Vercel nunca serve a API — só este frontend.

```
[ Vercel: SPA estático ]  --REST-->  [ Backend FastAPI ]
        (este repo)       --WS---->   (Socket.io + Redis)
```

## Requisitos

- Node.js 20+ (mesma linha usada pela imagem Docker)
- Um backend rodando (local ou remoto). Veja o `impostor-backend`.

## Rodar local (contra backend local)

A partir da raiz do repositório, o caminho completo pode subir frontend,
backend e Redis em containers:

```bash
docker compose up --build
```

O frontend fica em `http://localhost:8080` e a API em
`http://localhost:8000`.

Para desenvolver o frontend com hot reload:

1. Suba o backend em `http://localhost:8000` (uvicorn + Redis, ver README do backend).
2. Configure o frontend:

```bash
cp .env.example .env      # VITE_API_URL=http://localhost:8000
npm install
npm run dev               # http://localhost:5173
```

Sem `.env`, o `VITE_API_URL` cai por padrão em `http://localhost:8000`.

> CORS: em dev o backend aceita `CORS_ORIGINS=*`. Em produção, defina no backend
> `CORS_ORIGINS=https://sua-spa.vercel.app` (origem exata).

## Testar o fluxo com 3 jogadores

Abra 3 abas/janelas (ou anônima) em `localhost:5173`:

1. Aba 1 → **Criar sala** → anote o código.
2. Abas 2 e 3 → **Entrar** com o código.
3. Espere os 3 ficarem "ao vivo" (ponto verde) → host clica **Iniciar rodada**.
4. Cada aba vê seu papel (palavra, ou "impostor"). Host → **Abrir votação**.
5. Todos votam. A revelação é automática no último voto (ou host **Revelar agora**).
6. Host → **Nova rodada**.

## Deploy na Vercel

1. Importe o repositório na Vercel (framework detectado: **Vite**).
2. Em *Settings → Environment Variables*, defina:
   `VITE_API_URL = https://seu-backend.onrender.com` (precisa ser **https**).
3. Deploy. O `vercel.json` já faz o rewrite de SPA (refresh em qualquer rota).
4. No backend, ajuste `CORS_ORIGINS` para a URL final da Vercel.

Build: `npm run build` → `dist/`. Preview local do build: `npm run preview`.

## Mapa do código

```
src/
  lib/
    session.ts   localStorage: token/codigo/player_id + cache do papel
    api.ts       cliente REST (comandos) + tipos + ApiError
    socket.ts    cliente Socket.io (eventos) — join_room dentro do connect
  hooks/
    useJogo.ts   estado da partida: hidrata via GET, reage aos eventos
  components/
    Home.tsx     criar sala / entrar por código
    Sala.tsx     header + comandos de host + roteamento por status
    Lobby.tsx    lista em tempo real, convite, iniciar
    Rodada.tsx   revelação do papel (herói) + ordem de fala
    Votacao.tsx  votar + barra de progresso + revelar
    Resultado.tsx impostor, palavra, mapa de votos, vencedor
    Encerrada.tsx tela de fim
  ui/Toasts.tsx  feedback transitório
```

## Decisões de projeto (ligadas ao manual)

- **A fase é decidida pelo `status`, nunca pelo nome do evento.** `round_reset`
  é reaproveitado para abrir votação **e** iniciar nova rodada — o hook lê
  `payload.status` para saber o que renderizar.
- **`your_role` não é recuperável por REST.** Guardamos o papel da rodada
  corrente em `localStorage` para sobreviver a um refresh no meio da partida.
  Se você entra depois do `iniciar`, a tela avisa que o papel só volta na
  próxima rodada (limitação do backend, salvo patch de reenvio).
- **Botão "Iniciar" só habilita com ≥3 jogadores e todos online**, porque quem
  não tem socket ativo no `iniciar` não recebe a palavra. O botão *Atualizar*
  no lobby ressincroniza os estados de conexão via `GET /sessoes`.
- **Reconexão automática:** o `join_room` fica dentro do handler `connect`, então
  reautentica a cada reconexão com o mesmo token.
- **UX de erro** cobre 401 (sessão expirada → volta ao início), 403 (ação de
  host), 404 (código inválido), 409 (regra inválida, mensagem do `detail`) e 422.
- **Empate na votação → impostor vence** (regra do backend). O resultado reflete
  isso; não há revotação no cliente.
```
