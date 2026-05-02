# 003 — Mapeamento de campos: Pinecone vs DynamoDB

Data: 2026-05-02

## Objetivo

Definir quais tipos de campos devem ir para o Pinecone, quais devem ir para o DynamoDB e quais podem aparecer nos dois por necessidade operacional.

## Regra-base

- Pinecone armazena contexto para recuperação semântica.
- DynamoDB armazena estado, controle e verdade operacional do sistema.

## Decisão prática

### Campos que tendem a ir para o Pinecone

Esses campos ajudam a recuperar o trecho certo do documento:

- `company_id`
- `tenant_id`
- `employee_id`
- `document_id`
- `payroll_period`
- `doc_type`
- `chunk_type`
- `page_number`
- `source_uri`
- `section_name`
- `language`
- `embedding_version`

### Por que eles vão para o Pinecone?

Porque são úteis para:
- filtrar resultados da busca vetorial
- restringir contexto ao employee correto
- limitar a consulta a um período específico
- recuperar evidências do documento original
- reduzir ruído na resposta do agente

## Campos que tendem a ir para o DynamoDB

Esses campos descrevem o estado do processo e a verdade operacional:

- `job_id`
- `status`
- `processing_version`
- `file_hash`
- `checksum`
- `created_at`
- `updated_at`
- `retry_count`
- `lock_status`
- `validation_status`
- `confidence_score`
- `pipeline_stage`
- `last_error`
- `extracted_payload`
- `audit_info`

### Por que eles vão para o DynamoDB?

Porque servem para:
- controlar ingestão e extração
- evitar duplicidade
- auditar o processamento
- retomar fluxo após falha
- registrar a versão que produziu o resultado
- persistir o payload final estruturado

## Campos que podem aparecer nos dois

Alguns campos podem ser duplicados, mas por motivos diferentes.

### Exemplos

| Campo | Pinecone | DynamoDB | Motivo |
|---|---|---|---|
| `company_id` | sim | sim | filtro de recuperação + organização operacional |
| `employee_id` | sim | sim | isolamento da busca + vínculo com o resultado final |
| `document_id` | sim | sim | rastrear chunk e estado do documento |
| `payroll_period` | sim | sim | recuperar contexto e versionar processamento |
| `processing_version` | às vezes | sim | recuperação histórica + rastreabilidade |

### Regra de duplicação

Duplicar apenas quando o mesmo campo tiver usos diferentes:
- no Pinecone, para buscar melhor
- no DynamoDB, para controlar melhor

Se o campo não melhora uma dessas duas responsabilidades, não vale duplicar.

## Anti-padrões

- armazenar payload completo de extração no Pinecone
- usar metadata do Pinecone como base transacional
- guardar chunks no DynamoDB só para consulta textual
- repetir todos os atributos nos dois sistemas sem distinção
- misturar logs de execução com metadados de recuperação

## Exemplo concreto no caso HCM/Payroll

### No Pinecone

Um chunk de earnings de um employee pode ter metadata como:

- `company_id = northbridge`
- `employee_id = E1024`
- `document_id = comp-4821_202502`
- `payroll_period = 2025-02`
- `chunk_type = earnings`
- `page_number = 3`
- `source_uri = s3://.../comp-4821_202502.pdf`

Isso ajuda o agente a encontrar o trecho certo da folha de pagamento.

### No DynamoDB

O mesmo caso pode ter um item com:

- `job_id = run_123`
- `status = processed`
- `file_hash = abc123...`
- `processing_version = 0.1.0`
- `validation_status = validated`
- `confidence_score = 0.97`
- `extracted_payload = {...}`

Isso ajuda o sistema a saber que o documento já foi processado e qual saída é válida.

## Tabela de decisão rápida

| Tipo de informação | Vai para Pinecone? | Vai para DynamoDB? | Motivo principal |
|---|---:|---:|---|
| Texto semântico do documento | sim | não | recuperação por similaridade |
| Chunk de evidência | sim | não | suporte à resposta explicável |
| Estado do job | não | sim | controle de fluxo |
| Hash do arquivo | não | sim | idempotência |
| Período de payroll | sim | sim | recuperação + rastreabilidade |
| Employee ID | sim | sim | filtro + vínculo operacional |
| Resultado final estruturado | não | sim | verdade operacional |
| Logs de execução | não | sim | auditoria e troubleshooting |

## Frase de referência

Pinecone responde: "onde está o trecho certo?"
DynamoDB responde: "qual é o estado certo?"

## Decisão para o projeto

Para este repositório, o padrão recomendado é:

- Pinecone: chunks, evidências e filtros de recuperação
- DynamoDB: estado, versionamento, idempotência, auditoria e payload final

## Próxima nota útil

A próxima decisão natural é definir a estrutura de metadados do documento em nível de ingestão:
- quais campos o arquivo precisa ter na entrada
- quais campos serão derivados
- quais campos serão persistidos como output final
