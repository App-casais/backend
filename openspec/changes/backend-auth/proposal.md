## Why

Habilitar contas de adultos, sessões rotativas e autorização explícita para usuário e administrador.

## What Changes

- Cadastro/login/refresh/logout; Argon2id e JWT; rotação e detecção de reuso de refresh token; perfil /me; dependências de autorização; CLI para primeiro admin; rate limiting; auditoria de promoção.
- Pré-requisitos: Fases 1 e 2 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-03-autenticacao-e-perfis.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-03-autenticacao-e-perfis.md).

## Capabilities

### New Capabilities
- `authentication`: backend — fase 3: autenticação e perfis.

### Modified Capabilities

Nenhuma.

## Impact

API de autenticação, tabela refresh_tokens, audit_log e CLI. A implementação acontece neste repositório; os requisitos de origem estão em `backend/fase-03-autenticacao-e-perfis.md`.
