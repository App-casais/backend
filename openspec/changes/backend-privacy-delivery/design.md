## Context

Esta proposta converte a fase planejada `backend/fase-10-notificacoes-privacidade-e-entrega.md` em uma unidade OpenSpec implementável. Os requisitos detalhados de produto, rotas, arquivos, testes e fora de escopo continuam na fase de origem; o código vive neste repositório (backend). As fases de origem e `docs/` ficam no repositório [project-overview](https://github.com/App-casais/project-overview).

## Goals / Non-Goals

**Goals:** entregar a capacidade da fase e seus critérios de aceite, mantendo compatibilidade com `docs/01_contrato_api.md`.

**Non-Goals:** implementar fases posteriores ou alterar decisões de produto que não estejam nesta proposta.

## Decisions

- Usar a fase de origem como referência detalhada e este OpenSpec como unidade de planejamento/validação.
- Stack: Django 4.2 + Django REST Framework + drf-spectacular (Swagger em `/api/docs/`) + PostgreSQL 16 (docker-compose) + Django ORM/migrations + testes `manage.py test`; Argon2/JWT (PyJWT) e cifra de comentários (`cryptography`). Decisão do usuário: Django (substitui a stack assíncrona inicialmente planejada nas fases de origem).
- Código simples: APIView DRF em `apps/core/views_*.py`, regras em `apps/core/services_*.py`, rotas em `apps/core/urls_*.py`.
- Preservar regras compartilhadas; qualquer divergência de contrato deve ser registrada e corrigida conforme o fluxo documentado.
- Respeitar pré-requisitos: Fases 1 a 9 concluídas.

## Risks / Trade-offs

- [Risco] Regras de origem podem divergir do contrato comum → revisar ambos antes de implementar e corrigir o contrato na mesma mudança quando necessário.
- [Risco] Dados íntimos podem vazar por uma nova rota, log ou push → cobrir autorização e filtragem com cenários dedicados.

## Migration Plan

Aplicar migrations Django (`python manage.py migrate`). Fazer rollback com `python manage.py migrate core <migration anterior>` onde a migration for reversível. Nenhuma implantação real está incluída nesta proposta.

## Open Questions

Resolver apenas as pendências marcadas como bloqueantes na fase; as dúvidas gerais listadas como não bloqueantes permanecem em aberto.
