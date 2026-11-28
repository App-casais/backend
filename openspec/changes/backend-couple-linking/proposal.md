## Why

Permitir vínculo consensual e privado entre exatamente duas contas adultas.

## What Changes

- Convites de uso único com hash e expiração; aceitar convite; consultar casal atual; desvincular; controle de acesso e auditoria sem conteúdo do convite.
- Pré-requisitos: Fases 1 a 3 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-04-vinculo-do-casal.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-04-vinculo-do-casal.md).

## Capabilities

### New Capabilities
- `couple-linking`: backend — fase 4: vínculo do casal.

### Modified Capabilities

Nenhuma.

## Impact

Rotas /couples, couples/couple_members/couple_invites e índices ativos. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-04-vinculo-do-casal.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
