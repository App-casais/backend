## Context

Esta proposta converte a fase planejada `backend/fase-10-notificacoes-privacidade-e-entrega.md` em uma unidade OpenSpec implementável. Os requisitos detalhados de produto, rotas, arquivos, testes e fora de escopo continuam na fase de origem; o código vive no repositório backend separado.

## Goals / Non-Goals

**Goals:** entregar a capacidade da fase e seus critérios de aceite, mantendo compatibilidade com `docs/01_contrato_api.md`.

**Non-Goals:** implementar fases posteriores ou alterar decisões de produto que não estejam nesta proposta.

## Decisions

- Usar a fase de origem como referência detalhada e este OpenSpec como unidade de planejamento/validação.
- Preservar stack e regras compartilhadas; qualquer divergência de contrato deve ser registrada e corrigida conforme o fluxo documentado.
- Respeitar pré-requisitos: Fases 1 a 9 concluídas.

## Risks / Trade-offs

- [Risco] Regras de origem podem divergir do contrato comum → revisar ambos antes de implementar e corrigir o contrato na mesma mudança quando necessário.
- [Risco] Dados íntimos podem vazar por uma nova rota, log ou push → cobrir autorização e filtragem com cenários dedicados.

## Migration Plan

Aplicar migrações conforme a fase. Fazer rollback por downgrade reversível onde previsto. Nenhuma implantação real está incluída nesta proposta.

## Open Questions

Resolver apenas as pendências marcadas como bloqueantes na fase; as dúvidas gerais listadas como não bloqueantes permanecem em aberto.
