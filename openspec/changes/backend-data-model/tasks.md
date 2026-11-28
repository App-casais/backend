## 1. Planejamento e contratos

- [ ] 1.1 Confirmar os pré-requisitos (Fase 1 concluída.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [ ] 1.2 Conferir [`backend/fase-02-modelo-de-dados.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-02-modelo-de-dados.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [ ] 2.1 Definir os modelos Django ORM em `apps/core/models.py`: users, couples, couple_members, couple_invites, tracks, levels, questions, question_versions, catalog_imports, enrollments, rounds, answers, guesses, comments (cifrado), reflections, round_results, rewards, reports, audit_log, metrics.
- [ ] 2.2 Gerar migration Django reversível (`apps/core/migrations/`) e verificar `migrate`, `migrate core <anterior>` e novo `migrate`.
- [ ] 2.3 Declarar `UniqueConstraint`/`CheckConstraint`/índices (inclusive parcial para um único casal ativo por usuário e posição única por nível entre perguntas ativas).
- [ ] 2.4 Usar `JSONField` (JSONB no Postgres 16) para payloads estruturados (opções, histórico de importação, relatório).
- [ ] 2.5 Implementar seeds idempotentes (`apps/core/seeds.py`, `manage.py seed`) com 3 trilhas, 30 níveis e sugestões neutras de prêmio, sem nenhuma pergunta semeada.
- [ ] 2.6 Garantir isolamento de testes com o banco de teste do Django (`TestCase`).
- [ ] 2.7 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.8 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [ ] 3.1 Testes Django (`apps/core/tests/test_models.py`): migrate/rollback reversível, usuário em dois casais ativos recusado, posição ativa duplicada recusada, JSONB persiste estruturado, catálogo sem perguntas semeadas.
- [ ] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-02-modelo-de-dados.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-02-modelo-de-dados.md).
- [ ] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
