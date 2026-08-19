.PHONY: up down build restart logs ps test test-unit test-api migrate seed shell-backend shell-db

# ── Docker Compose ────────────────────────────────────────────
up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build --no-cache

restart:
	docker compose restart

logs:
	docker compose logs --tail=100 -f

ps:
	docker compose ps

# ── Development ───────────────────────────────────────────────
dev-backend:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend:
	cd frontend && npm run dev

install-frontend:
	cd frontend && npm install --legacy-peer-deps

# ── Database ──────────────────────────────────────────────────
migrate:
	docker compose exec backend alembic upgrade head

migrate-local:
	cd backend && alembic upgrade head

seed:
	docker compose exec backend python -c "
	import asyncio
	from app.db.session import AsyncSessionLocal
	from app.data.demo.seeder import seed_demo_data
	async def run():
	    async with AsyncSessionLocal() as s:
	        await seed_demo_data(s)
	        await s.commit()
	asyncio.run(run())
	"

# ── Testing ───────────────────────────────────────────────────
test:
	cd backend && \
	PYTHONPATH=. \
	DATABASE_URL=sqlite+aiosqlite:///./test.db \
	DATABASE_URL_SYNC=sqlite:///./test.db \
	DEMO_MODE=true \
	pytest tests/ -v

test-unit:
	cd backend && PYTHONPATH=. pytest tests/unit/ -v

test-api:
	cd backend && \
	PYTHONPATH=. \
	DATABASE_URL=sqlite+aiosqlite:///./test.db \
	DATABASE_URL_SYNC=sqlite:///./test.db \
	DEMO_MODE=true \
	pytest tests/api/ -v

test-coverage:
	cd backend && PYTHONPATH=. pytest tests/ --cov=app --cov-report=html

# ── ML Training ───────────────────────────────────────────────
train:
	docker compose exec backend python -c "
	from app.ml.trainer import ModelTrainer
	t = ModelTrainer()
	results = t.train_all()
	for k, v in results.items():
	    print(f'{k}: R2={v.get(\"r2\",0):.4f}, MAE={v.get(\"mae\",0):.2f}')
	"

# ── Shell access ──────────────────────────────────────────────
shell-backend:
	docker compose exec backend bash

shell-db:
	docker compose exec postgres psql -U aqi_user -d aqi_db

# ── Cleanup ───────────────────────────────────────────────────
clean:
	docker compose down -v
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
	rm -f backend/test*.db

# ── Full reset ────────────────────────────────────────────────
reset: clean build up
	@echo "Waiting for services..."
	@sleep 20
	@docker compose ps
