## 1. Planejamento e contratos

- [ ] 1.1 Confirmar os pré-requisitos (Nenhum.) no repositório backend (`python manage.py migrate` e `python manage.py test` verdes).
- [ ] 1.2 Conferir [`backend/fase-01-fundacao.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-01-fundacao.md) e [`docs/01_contrato_api.md`](https://github.com/App-casais/project-overview/blob/main/docs/01_contrato_api.md); alinhar com o app mobile (`lib/core/models/models.dart`, `lib/core/network/api.dart`) e registrar divergências na seção da fase.

## 2. Implementação

- [ ] 2.1 Criar o projeto Django 4.2 + DRF (`config/settings.py`, `config/urls.py`) com configuração lida do ambiente e validada na inicialização (falha clara se faltar `DATABASE_URL`/segredos).
- [ ] 2.2 Expor `GET /api/v1/health` (200 sem consultar o banco) e `GET /api/v1/ready` (200 se `SELECT 1` no Postgres funcionar, 503 caso contrário) como APIView DRF.
- [ ] 2.3 Configurar `drf-spectacular` com Swagger em `/api/docs/` e schema em `/api/schema/`.
- [ ] 2.4 Implementar `apps/core/errors.py` (`AppError(code, message, status)`) e o exception handler DRF no formato de erro de `docs/01_contrato_api.md`.
- [ ] 2.5 Configurar logging JSON (`LOGGING` no settings) com filtro que remove senhas, tokens, comentários e conteúdo íntimo.
- [ ] 2.6 Criar `docker-compose.yml` com Postgres 16 e `Makefile` (`make up`, `make test`, `make migrate`); dependências em `requirements.txt`.
- [ ] 2.7 Garantir que a migration inicial aplica com `python manage.py migrate` num banco limpo.
- [ ] 2.8 Configurar CI (GitHub Actions) com Postgres 16 executando `manage.py migrate`, `manage.py test` e `spectacular --validate`.
- [ ] 2.9 Anotar cada view com `@extend_schema(tags=[...])`; `python manage.py spectacular --validate --fail-on-warn` deve passar.
- [ ] 2.10 Atualizar documentação e README do backend conforme a fase.

## 3. Verificação

- [ ] 3.1 Testes Django (`apps/core/tests/test_foundation.py`, `manage.py test`): health 200, ready reflete o banco, formato de erro do contrato, filtro de logs removendo campos sensíveis.
- [ ] 3.2 Executar `python manage.py test` (suíte inteira) e os critérios de aceite de [`backend/fase-01-fundacao.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-01-fundacao.md).
- [ ] 3.3 Verificar privacidade (nada íntimo em logs/erros), permissões (404 para recurso de outro casal; admin sem dados íntimos) e migrations aplicáveis; corrigir falhas antes de concluir.
