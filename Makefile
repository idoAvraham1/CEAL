# CEAL developer entrypoints.
# Requires: python3.11 venv per service OR docker compose. See README.

.PHONY: help test test-guardrails test-rag test-session test-vision \
        ragas up up-ec2 down build skills-check fmt

help:
	@echo "CEAL make targets:"
	@echo "  make test            - run all service test suites"
	@echo "  make test-guardrails - guardrails tests only"
	@echo "  make ragas           - run RAG Ragas eval (thresholds in docs/rag-corpus.md)"
	@echo "  make skills-check     - print the loaded skills taxonomy"
	@echo "  make up               - docker compose up (local, ports 8001-8004)"
	@echo "  make up-ec2           - docker compose up with EC2 internal-only overlay"
	@echo "  make down             - docker compose down"

# Run each suite with the repo root on PYTHONPATH so `shared` imports resolve.
PYTHONPATH := $(CURDIR)
export PYTHONPATH

test: test-guardrails test-rag test-session test-vision

test-guardrails:
	python -m pytest services/guardrails/tests -q

test-rag:
	python -m pytest services/rag/tests -q

test-session:
	python -m pytest services/session/tests -q

test-vision:
	python -m pytest services/vision/tests -q

ragas:
	cd services/rag && python -m evals.run_ragas

skills-check:
	python -m shared.skills

up:
	docker compose up --build

up-ec2:
	docker compose -f docker-compose.yml -f docker-compose.ec2.yml up --build -d

down:
	docker compose down
