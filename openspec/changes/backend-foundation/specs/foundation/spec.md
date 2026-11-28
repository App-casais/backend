## ADDED Requirements

### Requirement: Fase 1: Fundação
O backend SHALL cumprir os critérios da fase `backend/fase-01-fundacao.md` sem violar as regras compartilhadas de privacidade e segurança.

#### Scenario: Entrega funcional da fase
- **WHEN** a fase for implementada conforme seus pré-requisitos
- **THEN** cada critério de aceite descrito em `backend/fase-01-fundacao.md` será verificável por testes automatizados ou inspeção de contrato

#### Scenario: Preservação de privacidade
- **WHEN** a capacidade tratar dados de usuário ou do casal
- **THEN** somente dados autorizados serão expostos e conteúdo íntimo não aparecerá em logs, erros ou notificações

#### Scenario: Falha ou estado não permitido
- **WHEN** uma requisição violar validação, autorização ou estado de domínio definido para a fase
- **THEN** a API responderá com o código e formato de erro definidos no contrato compartilhado, sem revelar conteúdo privado

### Requirement: Critérios de aceite específicos
A capacidade SHALL atender estes resultados de fase: A aplicação inicia com configuração validada; /health responde 200 e /ready reflete disponibilidade do banco; erros seguem docs/01_contrato_api.md; logs removem campos sensíveis; migration inicial aplica; CI cobre `manage.py test`, `spectacular --validate` e checagens do Django.

#### Scenario: Verificação dos resultados
- **WHEN** os testes e verificações da fase forem executados
- **THEN** os resultados acima serão confirmados, incluindo migrações e limites de acesso quando aplicáveis
