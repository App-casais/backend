## Why

Permitir que admins mantenham o catálogo validado no banco, sem embutir perguntas na aplicação.

## What Changes

- Esquema estrito para JSON de catálogo; dry-run; importação transacional; versionamento de perguntas; snapshots; desativação em vez de apagar; histórico JSONB e auditoria.
- Pré-requisitos: Fases 1 a 4 concluídas.
- Escopo, regras e critérios completos permanecem detalhados em [`backend/fase-05-catalogo-importacao-json.md`](https://github.com/App-casais/project-overview/blob/main/backend/fase-05-catalogo-importacao-json.md).

## Capabilities

### New Capabilities
- `catalog-import`: backend — fase 5: catálogo e importação json.

### Modified Capabilities

Nenhuma.

## Impact

API /admin/catalog/import, tabelas questions/question_versions/catalog_imports e JSONB. A implementação acontece neste repositório; os requisitos de origem estão em `backend/fase-05-catalogo-importacao-json.md`.
