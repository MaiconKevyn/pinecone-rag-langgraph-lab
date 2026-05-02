.PHONY: up down ingest query test lint

PYTHONPATH := $(shell pwd)

up:
	docker compose up -d
	@echo "DynamoDB Local running on http://localhost:8000"

down:
	docker compose down

ingest:
	@test -n "$(FILE)" || (echo "Usage: make ingest FILE=data/payroll_pdfs/file.pdf" && exit 1)
	PYTHONPATH=$(PYTHONPATH) python scripts/ingest_local.py $(FILE)

query:
	@test -n "$(Q)" || (echo 'Usage: make query Q="sua pergunta aqui"' && exit 1)
	PYTHONPATH=$(PYTHONPATH) python scripts/query_local.py "$(Q)"

test:
	PYTHONPATH=$(PYTHONPATH) pytest tests/ -v

lint:
	ruff check .
