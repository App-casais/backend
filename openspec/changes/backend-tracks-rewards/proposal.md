## Why

Configurar escolha consensual de trilha e prêmios para habilitar o início seguro das rodadas.

## What Changes

- Aceite dos dois para nova trilha e troca; arquivamento do progresso anterior; mapa dos 10 níveis; prêmios sugeridos e personalizados sujeitos a aceite de ambos; disponibilidade apenas de nível jogável.
- Pré-requisitos: Fases 1 a 5 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-06-trilhas-niveis-e-premios.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-06-trilhas-niveis-e-premios.md).

## Capabilities

### New Capabilities
- `tracks-and-rewards`: backend — fase 6: trilhas, níveis e prêmios.

### Modified Capabilities

Nenhuma.

## Impact

APIs /couples/me/tracks, /levels e /rewards; enrollment e recompensas. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-06-trilhas-niveis-e-premios.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
