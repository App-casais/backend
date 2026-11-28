## ADDED Requirements

### Requirement: Fase 7: Motor da rodada
O backend SHALL cumprir os critérios da fase `backend/fase-07-motor-da-rodada.md` sem violar as regras compartilhadas de privacidade e segurança.

#### Scenario: Entrega funcional da fase
- **WHEN** a fase for implementada conforme seus pré-requisitos
- **THEN** cada critério de aceite descrito em `backend/fase-07-motor-da-rodada.md` será verificável por testes automatizados ou inspeção de contrato

#### Scenario: Preservação de privacidade
- **WHEN** a capacidade tratar dados de usuário ou do casal
- **THEN** somente dados autorizados serão expostos e conteúdo íntimo não aparecerá em logs, erros ou notificações

#### Scenario: Falha ou estado não permitido
- **WHEN** uma requisição violar validação, autorização ou estado de domínio definido para a fase
- **THEN** a API responderá com o código e formato de erro definidos no contrato compartilhado, sem revelar conteúdo privado

### Requirement: Critérios de aceite específicos
A capacidade SHALL atender estes resultados de fase: Ações só avançam no estado e pelo jogador corretos; todas as sete respostas/palpites são exigidas; conteúdo do parceiro e gabarito ficam ocultos; envio duplicado não duplica transição; comentários não ficam em claro; rodada exige prêmio aceito.

#### Scenario: Verificação dos resultados
- **WHEN** os testes e verificações da fase forem executados
- **THEN** os resultados acima serão confirmados, incluindo migrações e limites de acesso quando aplicáveis
