## ADDED Requirements

### Requirement: Fase 9: Prêmio, progressão e relatório
O backend SHALL cumprir os critérios da fase `backend/fase-09-premio-progressao-e-relatorio.md` sem violar as regras compartilhadas de privacidade e segurança.

#### Scenario: Entrega funcional da fase
- **WHEN** a fase for implementada conforme seus pré-requisitos
- **THEN** cada critério de aceite descrito em `backend/fase-09-premio-progressao-e-relatorio.md` será verificável por testes automatizados ou inspeção de contrato

#### Scenario: Preservação de privacidade
- **WHEN** a capacidade tratar dados de usuário ou do casal
- **THEN** somente dados autorizados serão expostos e conteúdo íntimo não aparecerá em logs, erros ou notificações

#### Scenario: Falha ou estado não permitido
- **WHEN** uma requisição violar validação, autorização ou estado de domínio definido para a fase
- **THEN** a API responderá com o código e formato de erro definidos no contrato compartilhado, sem revelar conteúdo privado

### Requirement: Critérios de aceite específicos
A capacidade SHALL atender estes resultados de fase: Empate exige proposta e confirmação de pessoas distintas; próximo nível libera após conclusão; relatório existe apenas ao terminar os dez níveis; denominador exclui respostas retiradas; histórico não expõe conteúdo retirado nem progresso detalhado arquivado.

#### Scenario: Verificação dos resultados
- **WHEN** os testes e verificações da fase forem executados
- **THEN** os resultados acima serão confirmados, incluindo migrações e limites de acesso quando aplicáveis
