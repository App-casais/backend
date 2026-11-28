## ADDED Requirements

### Requirement: Fase 10: Notificações, privacidade e entrega
O backend SHALL cumprir os critérios da fase `backend/fase-10-notificacoes-privacidade-e-entrega.md` sem violar as regras compartilhadas de privacidade e segurança.

#### Scenario: Entrega funcional da fase
- **WHEN** a fase for implementada conforme seus pré-requisitos
- **THEN** cada critério de aceite descrito em `backend/fase-10-notificacoes-privacidade-e-entrega.md` será verificável por testes automatizados ou inspeção de contrato

#### Scenario: Preservação de privacidade
- **WHEN** a capacidade tratar dados de usuário ou do casal
- **THEN** somente dados autorizados serão expostos e conteúdo íntimo não aparecerá em logs, erros ou notificações

#### Scenario: Falha ou estado não permitido
- **WHEN** uma requisição violar validação, autorização ou estado de domínio definido para a fase
- **THEN** a API responderá com o código e formato de erro definidos no contrato compartilhado, sem revelar conteúdo privado

### Requirement: Critérios de aceite específicos
A capacidade SHALL atender estes resultados de fase: Push e logs nunca contêm dados íntimos; export inclui somente dados do titular; purge elimina conteúdo vencido; métricas omitem grupos abaixo de cinco casais e identificadores individuais; OpenAPI sincronizado; E2E exercita jornada.

#### Scenario: Verificação dos resultados
- **WHEN** os testes e verificações da fase forem executados
- **THEN** os resultados acima serão confirmados, incluindo migrações e limites de acesso quando aplicáveis
