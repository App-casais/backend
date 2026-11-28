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

APIs /rounds, regras de estado, crypto, transações e eventos RoundAdvanced. A implementação acontece neste repositório; os requisitos de origem estão em `backend/fase-07-motor-da-rodada.md`.
