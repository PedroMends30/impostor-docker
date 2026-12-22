# Impostor

Jogo multiplayer em tempo real, a partir de 3 jogadores, com backend em AKS e frontend na Vercel.

**Jogar:** https://jogos.pedromends30.dev

## Arquitetura

```mermaid
flowchart LR
    J[Jogador] -->|HTTPS| V[Frontend<br/>React + Vite na Vercel]
    J -->|HTTPS / Socket.IO| LB[Azure Load Balancer]
    subgraph AKS
        LB --> C[Caddy<br/>TLS e proxy reverso]
        C --> A[Backend<br/>FastAPI + Socket.IO]
        A --> R[(Redis)]
    end
    ACR[Azure Container Registry] -.imagem.-> A
```

## CI/CD

```mermaid
flowchart LR
    P[Push na main] --> T[pytest com Redis]
    T --> L[Login na Azure via OIDC]
    L --> B[az acr build<br/>tag = SHA do commit]
    B --> D[kubectl apply]
    D --> S[rollout status]
```

Pull requests que alteram o backend rodam apenas os testes.

## Decisões técnicas

| Decisão | Motivo | Custo da escolha |
|---|---|---|
| Frontend na Vercel | Deploy separado do backend | Exige CORS e HTTPS no backend |
| Caddy como proxy | Certificado TLS automático e suporte a WebSocket | Não é um Ingress Controller, com roteamento declarado no comando |
| Backend como `ClusterIP` | Só o Caddy fica exposto | Todo acesso passa por ele |
| Redis no cluster | Simples e barato | Sem persistência nem senha |
| Uma réplica do backend | Evita coordenar Socket.IO entre pods | Sem alta disponibilidade |
| OIDC no GitHub Actions | Nenhuma senha da Azure armazenada | Configuração inicial mais trabalhosa |
| Tag de imagem por SHA | Cada deploy é rastreável ao commit | O registry acumula imagens |

## Rate limit

Janela fixa de 120 requisições HTTP por minuto por IP, com contador no Redis. Excedido o limite, a API responde `429`. Se o Redis falhar, as requisições são liberadas. O Service do Caddy usa `externalTrafficPolicy: Local` para preservar o IP do cliente. Eventos do Socket.IO não são limitados.

## Rodando localmente

Na raiz do repositório, o caminho mais próximo do ambiente de containers é:

```bash
docker compose up --build
```

- Frontend: `http://localhost:8080`
- API e documentação: `http://localhost:8000` e `/docs`
- Redis: `localhost:6379`

Para parar os containers mantendo os dados do Redis:

```bash
docker compose down
```

Para desenvolvimento dos serviços separadamente:

```bash
cd impostor-backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
docker run -d -p 6379:6379 redis:7
uvicorn app.main:asgi_app --reload
```

Em outro terminal, rode o frontend com `cd impostor-frontend`, `npm install`
e `npm run dev` (porta `5173`). Testes do backend: `pytest`.

## Deploy

Os manifestos ficam em `k8s/` e o workflow em `.github/workflows/deploy.yml`. O palavreado do jogo está em `impostor-backend/app/domain/wordbank.py`; alterações entram em produção após o push na `main`.

## Próximos passos

- Redis gerenciado ou com persistência e autenticação
- Probes de saúde e limites de recursos nos pods
- Rate limit nos eventos do Socket.IO
- Múltiplas réplicas com compartilhamento de eventos via Redis