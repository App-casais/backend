## Why

Concluir níveis e trilhas com escolha consensual de prêmio, histórico e relatório descritivo.

## What Changes

- Escolha de prêmio pelo vencedor ou confirmação mútua no empate; progressão; conclusão da trilha; relatório por regras sem IA; histórico paginado; exclusão de respostas retiradas das agregações.
- Pré-requisitos: Fases 1 a 8 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-09-premio-progressao-e-relatorio.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-09-premio-progressao-e-relatorio.md).

## Capabilities

### New Capabilities
- `progression-and-reports`: backend — fase 9: prêmio, progressão e relatório.

### Modified Capabilities

Nenhuma.

## Impact

APIs de prêmio, relatório e histórico; agregação determinística e status COMPLETED. A implementação acontece neste repositório (Django 4.2 + DRF + drf-spectacular + PostgreSQL 16); os requisitos de origem estão em `backend/fase-09-premio-progressao-e-relatorio.md`.

Contrato de API: [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md) (repo project-overview); a API é documentada em Swagger (`/api/docs/`) via drf-spectacular.
