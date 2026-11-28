## Why

Persistir as entidades de conta, casal, catálogo, jogo, privacidade, resultado e auditoria com restrições consistentes.

## What Changes

- Modelos Django ORM para as entidades especificadas; migração inicial reversível; índices e chaves; seeds de 3 trilhas, 30 níveis e sugestões neutras de prêmio; fixtures de banco isolado.
- Pré-requisitos: Fase 1 concluída.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-02-modelo-de-dados.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-02-modelo-de-dados.md).

## Capabilities

### New Capabilities
- `data-model`: backend — fase 2: modelo de dados.

### Modified Capabilities

Nenhuma.

## Impact

Django ORM, migrations Django, PostgreSQL 16 e JSONB. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-02-modelo-de-dados.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
