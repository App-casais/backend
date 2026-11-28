SHELL := /bin/bash
# Carrega variáveis de .env (gitignored); copie de .env.example
-include .env
export
VENV := .venv
PY := $(VENV)/bin/python
export DATABASE_URL ?= postgres://casais:casais@localhost:5432/casais
PORT ?= 8000

.PHONY: up down install db migrate seed test run

# Sobe tudo: Colima/Docker, Postgres, deps, migrations, seeds e o servidor
up: db install migrate seed run

db:
	@docker info >/dev/null 2>&1 || colima start
	docker compose up -d --wait db

install: $(VENV)/.installed
$(VENV)/.installed: requirements.txt
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install -q -r requirements.txt
	@touch $@

migrate: install
	$(PY) manage.py migrate

seed: install
	$(PY) manage.py seed

test: install
	$(PY) manage.py test

run: install
	@echo "API: http://localhost:$(PORT)/api/v1/health/  Swagger: http://localhost:$(PORT)/api/docs/"
	$(PY) manage.py runserver 0.0.0.0:$(PORT)

down:
	docker compose down
