# App Casais — Backend (Django)

Django 4.2 + Django REST Framework + drf-spectacular (Swagger).

## Setup
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed        # idempotente
python manage.py runserver
```

## Endpoints
- `GET /api/v1/health/` — health check
- `GET|POST /api/v1/pings/` — API de teste inicial
- `/api/docs/` — Swagger UI · `/api/schema/` — OpenAPI

## Testes
```bash
python manage.py test
```

## Configuração (env)
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (1/0), `DJANGO_ALLOWED_HOSTS`, `DATABASE_URL` (padrão: SQLite local; Postgres via `postgres://...` com `psycopg`).

## Estrutura
`config/` projeto · `apps/core/` modelos base, seeds (`seeds.py`, comando `seed`), API e testes em `tests/`.

> Nota: as propostas OpenSpec citam FastAPI/SQLAlchemy/Alembic; esta base usa Django por decisão posterior.

## Planejamento com OpenSpec

As dez mudanças planejadas para o backend estão em [`openspec/changes/`](openspec/changes/). Cada proposta referencia a fase correspondente no repositório [project-overview](https://github.com/App-casais/project-overview/tree/main/backend), que contém os requisitos detalhados, critérios de aceite e pré-requisitos.

```bash
openspec list --changes
openspec status --change backend-foundation
openspec validate --all --strict
```

Implemente as fases na ordem de dependência indicada. As propostas organizam o trabalho; as fases de origem e o contrato compartilhado definem o escopo completo do produto.
