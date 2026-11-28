## Why

Estabelecer o esqueleto executável e seguro do backend, com Django + Django REST Framework, PostgreSQL, observabilidade e CI.

## What Changes

- Serviço Django + Django REST Framework inicial; configurações seguras; health e readiness; erros padronizados; logs JSON filtrando dados sensíveis; Docker Compose; sessão Django ORM e migrations Django; testes (`manage.py test`), validação do schema drf-spectacular e CI.
- Pré-requisitos: Nenhum.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-01-fundacao.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-01-fundacao.md).

## Capabilities

### New Capabilities
- `foundation`: backend — fase 1: fundação.

### Modified Capabilities

Nenhuma.

## Impact

Docker, GitHub Actions, Django + Django REST Framework e PostgreSQL local. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-01-fundacao.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
