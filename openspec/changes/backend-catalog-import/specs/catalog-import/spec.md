## ADDED Requirements

### Requirement: Fase 5: Catálogo e importação JSON
O backend SHALL cumprir os critérios da fase `backend/fase-05-catalogo-importacao-json.md` sem violar as regras compartilhadas de privacidade e segurança.

#### Scenario: Entrega funcional da fase
- **WHEN** a fase for implementada conforme seus pré-requisitos
- **THEN** cada critério de aceite descrito em `backend/fase-05-catalogo-importacao-json.md` será verificável por testes automatizados ou inspeção de contrato

#### Scenario: Preservação de privacidade
- **WHEN** a capacidade tratar dados de usuário ou do casal
- **THEN** somente dados autorizados serão expostos e conteúdo íntimo não aparecerá em logs, erros ou notificações

#### Scenario: Falha ou estado não permitido
- **WHEN** uma requisição violar validação, autorização ou estado de domínio definido para a fase
- **THEN** a API responderá com o código e formato de erro definidos no contrato compartilhado, sem revelar conteúdo privado

### Requirement: Critérios de aceite específicos
A capacidade SHALL atender estes resultados de fase: Importação inválida não persiste item algum; importação válida cria/atualiza de forma idempotente e versionada; posição ativa duplicada é recusada; somente admin importa; admin não recebe acesso a dados de jogo.

#### Scenario: Verificação dos resultados
- **WHEN** os testes e verificações da fase forem executados
- **THEN** os resultados acima serão confirmados, incluindo migrações e limites de acesso quando aplicáveis
