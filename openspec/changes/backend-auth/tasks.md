## 1. Planejamento e contratos

- [x] 1.1 Confirmar os pré-requisitos (Fases 1 e 2 concluídas.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [x] 1.2 Conferir [`backend/fase-03-autenticacao-e-perfis.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-03-autenticacao-e-perfis.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [x] 2.1 Implementar `POST /auth/register` (bloqueia menores de 18, exige aceite de termos) em `apps/core/views_auth.py` como APIView DRF.
- [x] 2.2 Implementar `POST /auth/login` com hash Argon2id (`argon2-cffi`) e erros que não permitem enumeração de contas.
- [x] 2.3 Emitir access token JWT com PyJWT (`apps/core/security.py`) e refresh token opaco guardado apenas como hash.
- [x] 2.4 Implementar `POST /auth/refresh` com rotação (token anterior invalidado) e detecção de reuso que revoga as sessões da família.
- [ ] 2.5 Implementar `POST /auth/logout` e `GET/PATCH /users/me` (perfil).
- [x] 2.6 Implementar `apps/core/authentication.py` (autenticação DRF por JWT) e helpers de papel (`user_only`, `admin_only`); admin não joga.
- [x] 2.7 Criar comando de management para o primeiro admin, com registro da promoção em `audit_log`.
- [x] 2.8 Aplicar rate limiting (throttle DRF) em register/login/refresh; senhas e tokens nunca em logs.
- [x] 2.9 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.10 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [x] 3.1 Testes Django (`apps/core/tests/test_auth.py`, `APIClient`): menor bloqueado, termos obrigatórios, login sem enumeração, rotação e reuso de refresh, papéis nas rotas, ausência de segredos em logs.
- [x] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-03-autenticacao-e-perfis.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-03-autenticacao-e-perfis.md).
- [x] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
