## 1. Planejamento e contratos

- [ ] 1.1 Confirmar os pré-requisitos (Fases 1 a 8 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [ ] 1.2 Conferir [`backend/fase-09-premio-progressao-e-relatorio.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-09-premio-progressao-e-relatorio.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [ ] 2.1 Implementar escolha do prêmio pelo vencedor e proposta+confirmação por pessoas distintas no empate em `apps/core/views_progression.py`.
- [ ] 2.2 Implementar progressão de nível (próximo nível liberado após conclusão) e conclusão da trilha (status COMPLETED) em `apps/core/services_progression.py`.
- [ ] 2.3 Gerar relatório descritivo por regras determinísticas, somente após os dez níveis concluídos.
- [ ] 2.4 Excluir respostas retiradas das agregações e do denominador.
- [ ] 2.5 Implementar histórico paginado sem conteúdo retirado nem progresso detalhado arquivado.
- [ ] 2.6 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.7 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [ ] 3.1 Testes Django (`apps/core/tests/test_progression.py`): empate exige pessoas distintas, próximo nível libera, relatório só após dez níveis, denominador exclui retiradas, histórico sem conteúdo retirado.
- [ ] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-09-premio-progressao-e-relatorio.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-09-premio-progressao-e-relatorio.md).
- [ ] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
