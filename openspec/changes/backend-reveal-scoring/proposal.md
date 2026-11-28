## Why

Liberar comparação apenas depois da rodada completa, preservando privacidade, consentimento e resultado imutável.

## What Changes

- Cálculo transacional e imutável do placar/vencedor; endpoint de revelação; sugestões neutras por regra; comentários sob autorização; retirada irreversível de compartilhamento; reflexões privadas; transição após ambos verem.
- Pré-requisitos: Fases 1 a 7 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-08-revelacao-e-pontuacao.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-08-revelacao-e-pontuacao.md).

## Capabilities

### New Capabilities
- `reveal-and-reflections`: backend — fase 8: revelação e pontuação.

### Modified Capabilities

Nenhuma.

## Impact

API /rounds/{id}/reveal e alterações de answers/reflections/round_results. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-08-revelacao-e-pontuacao.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
