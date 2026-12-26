PY ?= .venv/bin/python
export PYTHONPATH := $(CURDIR):$(CURDIR)/python-backend
.PHONY: setup core full stop migrate generate demo run test benchmark failures evaluate ai lint
setup:
	python3 scripts/setup.py
	python3 -m venv .venv
	$(PY) -m pip install -r python-backend/requirements.lock
	cd node-backend && npm ci && npx prisma generate
	cd frontend && npm ci
	chmod +x scripts/*.sh docker/init.sh
core:
	docker compose --profile core up -d --build
full:
	docker compose --profile full up -d --build
stop:
	docker compose --profile full down
migrate:
	docker compose exec data alembic upgrade head
	docker compose exec gateway npm run migrate
generate:
	$(PY) datasets/generators/generate.py --mode clean $(ARGS)
	$(PY) datasets/generators/generate.py --mode corrupted $(ARGS)
demo:
	PUBLIC_URL=http://127.0.0.1:5173/api $(PY) scripts/demo.py
run:
	PUBLIC_URL=http://127.0.0.1:5173/api $(PY) scripts/demo.py --pipeline $(PIPELINE)
test:
	cd python-backend && ../$(PY) -m pytest --cov=app
	cd node-backend && npm test
	cd frontend && npm test
benchmark:
	$(PY) evaluation/benchmarks/run.py $(ARGS)
failures:
	$(PY) evaluation/reliability/run.py
evaluate:
	$(PY) evaluation/data_quality/evaluate.py
ai:
	$(PY) evaluation/ai/evaluate.py
lint:
	.venv/bin/ruff check python-backend ai
	cd node-backend && npm run lint && npm run build
	cd frontend && npm run build
