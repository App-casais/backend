# Brief para quem implementa o backend (Django 4.2 + DRF + drf-spectacular + PostgreSQL)

Repo: App-casais/backend (main). Requisitos de cada fase: `~/app casais/project-overview/backend/fase-NN-*.md` e `openspec/changes/backend-*/`.
Contrato: `~/app casais/project-overview/docs/01_contrato_api.md` (fonte) + `~/app casais/mobile/docs/CONTRACT_NOTES.md` e o código do app em `~/app casais/mobile/lib` (o app JÁ consome o contrato; os endpoints devem responder exatamente como `lib/core/models/models.dart` e `lib/core/network/api.dart` esperam). Regras de produto: `~/app casais/project-overview/docs/00_contexto_compartilhado.md`, `project-overview.md`.

## Já existe (main)
- `apps/core/models.py` completo (users, couples, invites, tracks/levels/questions, catalog imports, enrollments, rounds, answers, guesses, comments (cifrado), reflections, round_results, rewards, reports, audit_log, metrics) + migration 0002. NÃO altere models/migrations sem avisar o orquestrador (se faltar campo, avise).
- Auth JWT (`views_auth.py`, `security.py`, `authentication.py`), erros no formato do contrato (`errors.py`: `AppError(code, message, status)`), `crypto.py` (cifra de comentários), seeds (`seeds.py`, comando `seed`).
- `apps/core/helpers.py`: `data, actor, user_only, admin_only, couple_for, partner_for, audit, level_is_playable, track_is_playable, round_for, role_in`.
- Cada fase tem `apps/core/urls_<fase>.py` (lista `urlpatterns` vazia, já incluída em `urls.py`): coloque suas rotas ali; views em `apps/core/views_<fase>.py`; regras em `apps/core/services_<fase>.py`; testes em `apps/core/tests/test_<fase>.py`. NÃO edite `urls.py`, `views.py`, `views_auth.py` (exceto o mínimo indicado no seu escopo) nem arquivos de outras fases.
- Rotas sem barra final (`path("couples/me", ...)`), prefixo `/api/v1/` já aplicado.

## Regras
- Código simples (APIView + dicts/serializers simples), sem arquitetura elaborada, sem redundância (use helpers). Docstrings curtas em português ok; mensagens de erro em inglês curtas, sem conteúdo íntimo (padrão do projeto).
- Toda view com `@extend_schema(tags=[...], ...)` para o Swagger; `python manage.py spectacular --validate --fail-on-warn` deve passar (se falhar por causa de arquivo de OUTRA fase, ignore; corrija os seus).
- Segurança: servidor decide visibilidade; admin nunca lê dados íntimos; 404 (não 403) quando o recurso é de outro casal; nada íntimo em logs/erros; comentários cifrados (`crypto.encrypt/decrypt`).
- Mobile: o app está pronto; se o contrato divergir do app, siga o app (ou ajuste o contrato) e registre em `docs/01_contrato_api.md` no MESMO commit (somente a seção da sua fase).
- Testes: Django TestCase + APIClient; use factories pequenas dentro do próprio arquivo de teste (criar users via `User.objects.create(...)` com `security.hash_password` e tokens via `security.issue_access_token(user)`; ver `tests/test_auth.py`).

## Ambiente (IMPORTANTE: execução paralela)
- Cada agente trabalha no SEU git worktree: `git -C ~/"app casais"/backend worktree add ~/"app casais"/bw-<id> -b <branch> origin/main` (id e branch dados no seu prompt). Use o venv compartilhado: `~/"app casais"/backend/.venv/bin/python`.
- Banco próprio: `export DATABASE_URL=postgres://casais:casais@localhost:5432/casais_<id>` (já criado). Rode: `$PY manage.py migrate && $PY manage.py test apps.core.tests.test_<fase>` e, antes de publicar, a suíte inteira `$PY manage.py test`.
- Publicar: commits pequenos só dos seus arquivos (`git add <paths>`, nunca `-A`); `git pull --rebase origin main` e `git push origin HEAD:main`. Se o rebase conflitar, resolva mantendo o trabalho dos outros. Não mate processos fora do projeto; não suba o servidor na porta 8000 (use `runserver 800X` só se precisar).
- Marcar tasks: NÃO edite `openspec/changes/*/tasks.md` (o orquestrador marca ao final). Relatório final curto: endpoints, arquivos, testes, lacunas.
