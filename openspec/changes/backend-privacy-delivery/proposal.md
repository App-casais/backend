## Why

Preparar o backend para produção com push discreto, direitos de dados, endurecimento e contrato sincronizado.

## What Changes

- Registro de dispositivos e FCM; push genérico; exclusão/retenção e exportação individual; segurança e rate limits; métricas agregadas com limiar mínimo; E2E; exportação OpenAPI verificada no CI; runbook e imagem de entrega.
- Pré-requisitos: Fases 1 a 9 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-10-notificacoes-privacidade-e-entrega.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-10-notificacoes-privacidade-e-entrega.md).

## Capabilities

### New Capabilities
- `privacy-and-delivery`: backend — fase 10: notificações, privacidade e entrega.

### Modified Capabilities

Nenhuma.

## Impact

FCM, account/devices/metrics APIs, CLI, CI, docs/openapi.json e pipeline Docker. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-10-notificacoes-privacidade-e-entrega.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
