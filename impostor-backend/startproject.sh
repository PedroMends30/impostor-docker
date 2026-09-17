python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # ajuste REDIS_URL se preciso
docker run -p 6379:6379 redis:7 # ou um Redis já existente
uvicorn app.main:asgi_app --reload

