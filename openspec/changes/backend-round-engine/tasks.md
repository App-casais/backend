## 1. Planejamento e contratos

- [ ] 1.1 Confirmar os pré-requisitos (Fases 1 a 6 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [ ] 1.2 Conferir [`backend/fase-07-motor-da-rodada.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-07-motor-da-rodada.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [ ] 2.1 Implementar a máquina de sete estados da rodada em `apps/core/services_rounds.py` com validação de transições por jogador/estado.
- [ ] 2.2 Criar snapshot imutável das perguntas ao iniciar a rodada (`POST /rounds`).
- [ ] 2.3 Implementar salvamento retomável de respostas e palpites com pontuação parcial; exigir as sete respostas/palpites para concluir a etapa.
- [ ] 2.4 Ocultar conteúdo do parceiro e gabarito antes da revelação em todas as respostas da API.
- [ ] 2.5 Cifrar comentários com `apps/core/crypto.py` (`cryptography`); nada em claro no banco.
- [ ] 2.6 Tornar operações idempotentes e proteger contra concorrência com `transaction.atomic` + `select_for_update` na rodada.
- [ ] 2.7 Emitir evento interno de avanço (`RoundAdvanced`) sem conteúdo íntimo; views em `apps/core/views_rounds.py`.
- [ ] 2.8 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.9 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [ ] 3.1 Testes Django (`apps/core/tests/test_rounds.py`): transição só no estado/jogador corretos, sete respostas exigidas, ocultação do parceiro/gabarito, reenvio duplicado idempotente, comentário cifrado, rodada exige prêmio aceito.
- [ ] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-07-motor-da-rodada.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-07-motor-da-rodada.md).
- [ ] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
