# 001 — Pinecone metadata vs DynamoDB metadata

Data: 2026-05-02

## Contexto da pergunta

O projeto usa Pinecone e DynamoDB na mesma stack. A dúvida foi: se ambos podem armazenar metadata, qual é a diferença prática entre eles?

## Conclusão curta

- Pinecone metadata = metadata para recuperação vetorial e filtragem de busca.
- DynamoDB metadata = metadata operacional, transacional e de rastreabilidade.

## Papel do Pinecone

O metadata no Pinecone existe para ajudar a encontrar o trecho certo no momento da busca.

Uso típico:
- filtrar por `company_id`
- filtrar por `employee_id`
- filtrar por `document_id`
- filtrar por `payroll_period`
- filtrar por `doc_type`
- filtrar por `chunk_type`
- filtrar por `page_number`

Pergunta que o Pinecone responde:
- "qual trecho relevante devo recuperar agora?"

Ou seja, o metadata do Pinecone faz parte da camada de retrieval.

## Papel do DynamoDB

No DynamoDB, o metadata serve para controlar o sistema e registrar o estado do processo.

Uso típico:
- status de ingestão
- status de extração
- file hash / idempotência
- versionamento do pipeline
- timestamps de execução
- retries
- locks
- audit trail leve
- resultado estruturado final

Pergunta que o DynamoDB responde:
- "o que aconteceu com esse documento/processo e qual estado vale agora?"

Ou seja, o DynamoDB guarda a memória operacional do agente.

## Regra mental simples

- Pinecone = recuperar contexto
- DynamoDB = controlar estado

Outra forma de pensar:
- Pinecone guarda metadata para busca
- DynamoDB guarda metadata para operação

## Exemplo no caso HCM/Payroll

Um chunk de um documento com dados do employee E1024 pode ter no Pinecone:
- `company_id = northbridge`
- `employee_id = E1024`
- `payroll_period = 2025-02`
- `page_number = 3`
- `chunk_type = earnings`

Isso ajuda a recuperar o trecho exato durante a busca.

No DynamoDB, o mesmo caso pode ter:
- `ingestion_status = processed`
- `extraction_status = validated`
- `file_hash = ...`
- `pipeline_version = 0.1.0`
- `last_run_id = run_123`
- `extracted_payload = {...}`

Isso ajuda a saber o que foi processado, quando, por qual pipeline e qual resultado vale.

## Critério de decisão

Se a informação existe para responder a uma busca semântica ou aplicar filtro na recuperação, ela tende a ir para o Pinecone.

Se a informação existe para:
- orquestração
- estado
- auditoria
- versionamento
- reprocessamento
- idempotência
- resultado operacional

ela tende a ir para o DynamoDB.

## Anti-padrões a evitar

- duplicar tudo sem critério nos dois bancos
- usar DynamoDB como motor de busca semântica
- usar Pinecone como banco de verdade operacional
- guardar PDF completo em metadata
- misturar logs, estado e embeddings na mesma responsabilidade

## Decisão prática para este projeto

Para o caso de payroll/HCM:

### Pinecone metadata
- `company_id`
- `employee_id`
- `document_id`
- `payroll_period`
- `doc_type`
- `page_number`
- `chunk_type`
- `source_uri`

### DynamoDB metadata
- `job_id`
- `status`
- `version`
- `checksum`
- `timestamps`
- `retry_count`
- `validation_flags`
- `extracted_payload`
- `audit_info`

## Frase de referência

Pinecone ajuda o agente a lembrar onde está a evidência.
DynamoDB ajuda o sistema a saber o que já aconteceu.

## Próxima pergunta útil

A próxima decisão natural é definir:
- quais campos entram em Pinecone metadata
- quais campos entram no DynamoDB
- quais campos precisam existir nos dois por necessidade operacional
