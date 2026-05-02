# 006 — Threat model, classificação de dados e access patterns

Data: 2026-05-02

## Threat model

Threat model é a análise documentada de riscos, ameaças e pontos de falha de um sistema.

Ele responde perguntas como:
- quem pode atacar?
- o que pode vazar?
- por onde os dados passam?
- onde estão os pontos sensíveis?
- o que acontece se algo for exposto, corrompido ou reprocessado incorretamente?

Em um projeto de payroll/HCM, isso é essencial porque os documentos contêm PII e dados financeiros.

### O que documentar
- tipos de ameaça relevantes
- superfícies de ataque
- dados sensíveis expostos em cada etapa
- controles de mitigação
- impacto em caso de vazamento
- o que nunca pode ir para log, metadata ou índice sem proteção

## Classificação de dados

Classificação de dados é a separação formal dos dados por nível de sensibilidade.

Exemplo prático para payroll:
- público
- interno
- confidencial
- altamente sensível / PII

### Exemplos no projeto
- nome do employee: sensível
- salário: altamente sensível
- conta bancária: altamente sensível
- payroll period: interno
- document_id: interno
- chunk textual com valores financeiros: sensível

### Por que isso importa
A classificação define:
- onde o dado pode ser armazenado
- se pode entrar em metadata
- se precisa de hash ou pseudonimização
- se precisa de criptografia em campo
- se pode aparecer em logs
- se pode ir para Pinecone como texto puro

## Access patterns do DynamoDB

Access patterns são as consultas reais que o sistema precisa fazer com frequência.

No DynamoDB, eles devem ser definidos antes do schema, porque o modelo de chave é desenhado para responder esses acessos.

### Exemplos de access patterns para este projeto
- buscar o estado de um documento por `file_hash`
- listar jobs de um tenant em um `payroll_period`
- obter histórico de extração por `employee_id`
- consultar audit trail por `document_id`
- verificar idempotência de um arquivo já processado

### Por que isso é importante
Se os access patterns não forem definidos antes:
- o schema fica improvisado
- a tabela pode precisar de scans caros
- o desenho perde eficiência e clareza
- consultas críticas ficam difíceis de suportar

## Regra prática do projeto

- Threat model define os riscos.
- Classificação de dados define como tratar o conteúdo.
- Access patterns definem como o DynamoDB deve ser modelado.

## Decisão para o roadmap

Esses três itens são bloqueadores de arquitetura. Eles devem estar fechados antes de implementar o pipeline principal.
