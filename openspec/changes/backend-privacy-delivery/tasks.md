## 1. Planejamento e contratos

- [x] 1.1 Confirmar os pré-requisitos (Fases 1 a 9 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [x] 1.2 Conferir [`backend/fase-10-notificacoes-privacidade-e-entrega.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-10-notificacoes-privacidade-e-entrega.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [ ] 2.1 Implementar registro de dispositivos e interface `PushSender` com `FcmSender` e `FakePushSender` (testes/desenvolvimento) em `apps/core/views_privacy.py` e serviços.
- [ ] 2.2 Consumir `RoundAdvanced` enviando push genérico, sem conteúdo íntimo.
- [x] 2.3 Implementar exportação individual (somente dados do titular) e exclusão/retenção com comando de management que elimina conteúdo vencido.
- [ ] 2.4 Endurecer segurança (throttles DRF, `check --deploy`) e expor métricas agregadas omitindo grupos com menos de cinco casais e identificadores individuais.
- [ ] 2.5 Exportar OpenAPI com drf-spectacular para `docs/openapi.json` e verificar sincronia no CI.
- [ ] 2.6 Escrever teste E2E (`Django TestCase` + `APIClient`) da jornada completa; documentar runbook e `Dockerfile` de entrega.
- [x] 2.7 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.8 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [x] 3.1 Testes Django (`apps/core/tests/test_privacy.py`): push e logs sem dados íntimos, export só do titular, purge elimina vencidos, métricas omitem grupos pequenos, OpenAPI sincronizado, E2E da jornada.
- [x] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-10-notificacoes-privacidade-e-entrega.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-10-notificacoes-privacidade-e-entrega.md).
- [x] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
