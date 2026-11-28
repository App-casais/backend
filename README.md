# App para Casais — Backend

Backend do aplicativo para casais, planejado com Python 3.12, FastAPI, SQLAlchemy assíncrono, Alembic e PostgreSQL 16.

## Planejamento com OpenSpec

As dez mudanças planejadas para o backend estão em [`openspec/changes/`](openspec/changes/). Cada proposta referencia a fase correspondente no repositório [project-overview](https://github.com/App-casais/project-overview/tree/main/backend), que contém os requisitos detalhados, critérios de aceite e pré-requisitos.

```bash
openspec list --changes
openspec status --change backend-foundation
openspec validate --all --strict
```

Implemente as fases na ordem de dependência indicada. As propostas organizam o trabalho; as fases de origem e o contrato compartilhado definem o escopo completo do produto.
