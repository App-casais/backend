## Why

Implementar a jornada assíncrona de respostas e palpites sem expor gabaritos antes da revelação.

## What Changes

- Máquina de sete estados; snapshots imutáveis de perguntas; salvamento retomável de respostas e palpites; pontuação parcial; comentários criptografados; operações idempotentes e bloqueio contra concorrência; eventos internos de avanço.
- Pré-requisitos: Fases 1 a 6 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-07-motor-da-rodada.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-07-motor-da-rodada.md).

## Capabilities

### New Capabilities
- `round-engine`: backend — fase 7: motor da rodada.

### Modified Capabilities

Nenhuma.

## Impact

APIs /rounds, regras de estado, crypto, transações e eventos RoundAdvanced. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-07-motor-da-rodada.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
