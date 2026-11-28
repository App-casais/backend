## 1. Planejamento e contratos

- [x] 1.1 Confirmar os pré-requisitos (Fases 1 a 3 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [x] 1.2 Conferir [`backend/fase-04-vinculo-do-casal.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-04-vinculo-do-casal.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [x] 2.1 Implementar criação de convite de uso único (código aleatório, apenas o hash persistido, expiração) em `apps/core/views_couple.py`.
- [x] 2.2 Implementar aceitar convite criando casal com exatamente dois membros em `transaction.atomic` com `select_for_update` no convite.
- [x] 2.3 Recusar convite expirado, usado ou inválido e conta já vinculada, sem revelar detalhes.
- [x] 2.4 Implementar `GET /couples/me` (somente membros; 404 para quem não é do casal) e desvincular bloqueando acesso compartilhado.
- [x] 2.5 Registrar auditoria (`audit_log`) sem conteúdo do convite; regras em `apps/core/services_couple.py`, rotas em `apps/core/urls_couple.py`.
- [x] 2.6 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.7 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [x] 3.1 Testes Django (`apps/core/tests/test_couple.py`): convite expirado/usado/inválido, aceite válido cria casal de dois membros, conta vinculada não aceita novo vínculo, acesso restrito a membros, desvincular.
- [x] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-04-vinculo-do-casal.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-04-vinculo-do-casal.md).
- [x] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
