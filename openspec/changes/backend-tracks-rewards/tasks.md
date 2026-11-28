## 1. Planejamento e contratos

- [x] 1.1 Confirmar os pré-requisitos (Fases 1 a 5 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [x] 1.2 Conferir [`backend/fase-06-trilhas-niveis-e-premios.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-06-trilhas-niveis-e-premios.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [x] 2.1 Implementar escolha de trilha com aceite dos dois membros (`/couples/me/tracks`) em `apps/core/views_tracks.py`; ativa somente após ambos aceitarem.
- [x] 2.2 Implementar troca de trilha arquivando o enrollment anterior e reiniciando o progresso no novo.
- [x] 2.3 Implementar mapa dos 10 níveis (`/levels`) considerando apenas níveis jogáveis (7 perguntas ativas, `helpers.level_is_playable`).
- [x] 2.4 Implementar prêmios sugeridos e personalizados (`/rewards`) sujeitos ao aceite de ambos; exigir ao menos um prêmio aceito para iniciar rodada.
- [x] 2.5 Restringir consultas a membros do casal (404 para outros); regras em `apps/core/services_tracks.py`.
- [x] 2.6 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.7 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [x] 3.1 Testes Django (`apps/core/tests/test_tracks.py`): trilha só ativa após aceite dos dois, troca arquiva e reinicia, nível exige 7 perguntas ativas, rodada exige prêmio aceito, somente membros consultam.
- [x] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-06-trilhas-niveis-e-premios.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-06-trilhas-niveis-e-premios.md).
- [x] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
