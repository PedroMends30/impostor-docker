# Impostor Game — Backend

Backend do jogo da palavra secreta/impostor: sessão por código, sem login,
sorteio no servidor e sincronização em tempo real.

**Stack:** FastAPI (REST) + python-socketio (WebSocket) + Redis (estado +
pub/sub) + Pydantic (validação). Processo único ASGI.

## Por que não Vercel

Socket.io exige processo persistente com conexão TCP aberta e estado de
conexões (pub/sub) entre workers. Funções serverless da Vercel são efêmeras
e com timeout — a conexão WebSocket cai. Este serviço roda em host
persistente (**Render/Fly.io/Railway**). Vercel só serviria um frontend
estático futuro, nunca esta API.

## Arquitetura (camadas isoladas)

```
app/
  domain/        regras puras, testáveis, sem I/O
    models.py        Pydantic: Session, Player, Round, enums
    rules.py         sorteio de impostor/palavra/quem começa + apuração
    state_machine.py LOBBY -> EM_RODADA -> VOTACAO -> RESULTADO -> LOBBY
    wordbank.py      categorias e palavras
  infra/
    redis_client.py  cliente redis.asyncio (lazy)
    repository.py    domínio <-> Redis (chaves, TTL, tokens)
  services/
    game_service.py  orquestra domínio + infra + broadcast
  api/
    security.py      auth por session_token; exigir_host
    broadcast.py     emissão de eventos WS (your_role é privado!)
    rest.py          comandos (mudam estado)
    sockets.py       handlers Socket.io (join/leave/disconnect)
  core/sio.py        AsyncServer + AsyncRedisManager
  main.py            monta FastAPI + Socket.io no mesmo ASGI app
tests/             unitários do domínio (sem Redis/socket)
```

Princípio: `domain/` não sabe que Redis ou Socket.io existem. REST muda
estado; o resultado para todos é propagado via WebSocket.

## Rodando local

Requisito: Python 3.12 (mesma versão usada pela imagem Docker e pelo CI).

Para subir backend, frontend e Redis juntos a partir da raiz do repositório:

```bash
docker compose up --build
```

Para rodar o backend diretamente:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # ajuste REDIS_URL se preciso
docker run -p 6379:6379 redis:7 # ou um Redis já existente
uvicorn app.main:asgi_app --reload
```

- REST: `http://localhost:8000/sessoes` (docs em `/docs`)
- WebSocket: mesma origem, path padrão `/socket.io`
- Health: `GET /health`

## Fluxo de uso

1. `POST /sessoes` → host recebe `codigo`, `player_id`, `session_token`
2. Outros: `POST /sessoes/{codigo}/entrar` → recebem seu `session_token`
3. Cada cliente conecta ao Socket.io e emite `join_room { session_token }`
4. Host: `POST /sessoes/{codigo}/iniciar` → servidor sorteia; cada jogador
   recebe `your_role` **privado** (palavra ou "impostor"); todos recebem
   `game_started` (sem a palavra)
5. Host: `POST /sessoes/{codigo}/votacao` → abre votação
6. Jogadores: `POST /sessoes/{codigo}/votar { alvo_id }` → auto-revela quando
   todos votam (ou host força `POST /sessoes/{codigo}/revelar`)
7. `POST /sessoes/{codigo}/nova-rodada` → reseta respeitando histórico

## Eventos WebSocket

Cliente → servidor: `join_room`, `leave_room`
Servidor → sala: `player_joined`, `player_left`, `game_started`,
`vote_submitted`, `results_revealed`, `round_reset`, `session_closed`
Servidor → socket específico (privado): `your_role`

## Segurança

- `session_token` (opaco, em Redis com TTL) amarra `player_id + codigo`;
  exigido em toda ação. Impede falsificar `player_id` alheio.
- Ações de host (`iniciar`, `votacao`, `revelar`, `nova-rodada`) revalidam
  `host_id` a cada chamada.
- `your_role` nunca vai por broadcast — só para o socket do dono.
- Todo sorteio ocorre no servidor.
- TTL nas chaves de sessão limpa sessões órfãs sem cron.

## Testes

```bash
pytest
```

Cobrem o núcleo puro (sorteio, apuração, máquina de estados, projeção segura
de segredos) sem depender de Redis/socket.

## Escala

`AsyncRedisManager` sincroniza rooms entre múltiplas instâncias via pub/sub.
Para N>1 workers/instâncias, mantenha o mesmo `REDIS_URL` — o broadcast
continua consistente. Use Redis "de verdade" (TCP), não Upstash REST-only:
o pub/sub do manager precisa de conexão nativa.
