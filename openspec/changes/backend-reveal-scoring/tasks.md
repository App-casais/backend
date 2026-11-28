## 1. Planejamento e contratos

- [ ] 1.1 Confirmar os pré-requisitos (Fases 1 a 7 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [ ] 1.2 Conferir [`backend/fase-08-revelacao-e-pontuacao.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-08-revelacao-e-pontuacao.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [ ] 2.1 Implementar `GET /rounds/{id}/reveal` em `apps/core/views_reveal.py`, disponível apenas no estado REVELACAO.
- [ ] 2.2 Calcular placar/vencedor em `transaction.atomic` e gravar `round_results` imutável.
- [ ] 2.3 Gerar sugestões neutras por regras (sem IA) em `apps/core/services_reveal.py`.
- [ ] 2.4 Expor comentários ao parceiro somente quando autorizado; implementar retirada irreversível de compartilhamento sem alterar o placar.
- [ ] 2.5 Implementar reflexões privadas (nunca visíveis ao parceiro) e transição quando ambos marcarem como vista.
- [ ] 2.6 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.7 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [ ] 3.1 Testes Django (`apps/core/tests/test_reveal.py`): sem REVELACAO não há comparação, comentários só autorizados, retirada remove do histórico/relatório sem mudar placar, reflexões não cruzam usuários, ambos marcam vista.
- [ ] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-08-revelacao-e-pontuacao.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-08-revelacao-e-pontuacao.md).
- [ ] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
