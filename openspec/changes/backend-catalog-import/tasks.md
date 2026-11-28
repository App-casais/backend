## 1. Planejamento e contratos

- [ ] 1.1 Confirmar os pré-requisitos (Fases 1 a 4 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [ ] 1.2 Conferir [`backend/fase-05-catalogo-importacao-json.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-05-catalogo-importacao-json.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [ ] 2.1 Definir o esquema estrito do JSON de catálogo (validação em `apps/core/services_catalog.py`; campos desconhecidos recusados).
- [ ] 2.2 Implementar `POST /admin/catalog/import` (apenas admin) com modo dry-run sem persistência, em `apps/core/views_catalog.py`.
- [ ] 2.3 Executar a importação em `transaction.atomic`: erro em qualquer item não persiste nenhum; reimportar é idempotente.
- [ ] 2.4 Versionar perguntas (`question_versions`), manter snapshots e desativar em vez de apagar; recusar posição ativa duplicada.
- [ ] 2.5 Registrar histórico em `catalog_imports` (JSONB) e `audit_log`, sem expor dados de jogo ao admin.
- [ ] 2.6 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.7 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [ ] 3.1 Testes Django (`apps/core/tests/test_catalog.py`): importação inválida não persiste nada, válida é idempotente e versionada, posição duplicada recusada, somente admin importa, admin sem acesso a dados de jogo.
- [ ] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-05-catalogo-importacao-json.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-05-catalogo-importacao-json.md).
- [ ] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
