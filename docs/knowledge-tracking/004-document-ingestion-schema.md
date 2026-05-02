# 004 — Schema de ingestão do documento

Data: 2026-05-02

## Objetivo

Definir quais informações precisam existir na entrada de um documento, quais podem ser derivadas durante a ingestão e quais devem ser persistidas como saída operacional.

## Contexto

No caso HCM/Payroll, o documento não é apenas um PDF.
Ele é uma unidade de trabalho com:
- origem
- período
- empresa
- employee(s)
- estrutura textual
- evidências
- resultado extraído
- rastreabilidade

## Princípio de modelagem

Pensar em três camadas:

1. Campos de entrada
2. Campos derivados
3. Campos persistidos

Isso evita misturar o que vem do arquivo com o que o sistema calcula.

## 1. Campos de entrada

São os campos que o documento ou o payload de ingestão já deve fornecer.

### Metadados mínimos do arquivo
- `source_uri`
- `file_name`
- `file_hash`
- `company_id`
- `tenant_id`
- `document_type`
- `payroll_period`
- `language`
- `ingested_at`

### Metadados de contexto
- `source_system`
- `batch_id`
- `submission_channel`
- `environment`

### Conteúdo bruto
- texto extraído do PDF
- páginas
- blocos
- OCR, quando necessário

## 2. Campos derivados

São campos criados pelo pipeline a partir da leitura do documento.

### Derivações comuns
- `document_id`
- `chunk_id`
- `chunk_type`
- `section_name`
- `employee_id` identificado no texto
- `employee_name` identificado no texto
- `pay_period_start`
- `pay_period_end`
- `page_count`
- `language_detected`
- `extraction_confidence`
- `document_classification`

### Por que derivar esses campos?

Porque eles ajudam o sistema a:
- entender o documento
- separar contexto por employee
- recuperar trechos corretos no Pinecone
- validar consistência de extração
- decidir se o documento está pronto para resposta

## 3. Campos persistidos

São os campos que precisam sobreviver ao processamento e alimentar o estado do sistema.

### Persistência operacional no DynamoDB
- `job_id`
- `status`
- `processing_version`
- `validation_status`
- `retry_count`
- `last_error`
- `extracted_payload`
- `audit_info`
- `timestamps`

### Persistência semântica no Pinecone
- chunks do documento
- evidências relevantes
- metadados de recuperação
- embeddings

## Regra de separação

### Entrada
Representa o que veio do mundo externo.

### Derivação
Representa o que o sistema descobriu ou calculou.

### Persistência
Representa o que precisa ser lembrado para operação, auditoria e busca.

## Exemplo prático no cenário payroll

Imagine um PDF de payroll da empresa `Northbridge Manufacturing LLC`.

### Entrada
- PDF recebido por upload
- `source_uri = s3://bucket/comp-4821_202502.pdf`
- `payroll_period = 2025-02`
- `company_id = northbridge`

### Derivações
- identificar 8 employees no mesmo documento
- segmentar por employee
- classificar seções como earnings, deductions, taxes
- detectar páginas onde cada employee aparece
- calcular confiança da extração

### Persistência
- salvar chunks e metadados no Pinecone
- salvar estado e resultado final no DynamoDB

## O que não deve virar entrada

- resultados calculados pelo LLM
- estados internos do pipeline
- hashes derivados depois da ingestão
- identificadores gerados pelo sistema
- validações de processamento

Esses itens devem ser calculados, não assumidos como parte do arquivo de origem.

## O que não deve virar persistência primária

- texto bruto inteiro como verdade operacional
- logs excessivos misturados com dados de negócio
- chunks sem vínculo com documento e employee
- resultado final sem versionamento

## Checklist de ingestão ideal

Antes de processar um documento, o sistema deveria conseguir responder:

- de onde veio o arquivo?
- qual é o hash?
- qual empresa/tenant ele pertence?
- qual é o período de payroll?
- em qual idioma está?
- qual o tipo de documento?
- quantos employees aparecem nele?
- quais campos foram extraídos com confiança suficiente?
- qual versão do pipeline gerou isso?

## Decisão para o projeto

Para este repositório, o schema de ingestão deve ser desenhado para separar claramente:

- metadados de entrada
- entidades derivadas
- estado persistido
- evidência textual

Essa separação é importante porque melhora:
- auditabilidade
- reprocessamento
- consistência de extração
- clareza de arquitetura

## Frase de síntese

Um documento entra como arquivo bruto, passa por derivação de entidades e sai como estado rastreável + evidência recuperável.

## Próxima nota útil

A próxima decisão natural é definir o esquema de metadados do documento final e o contrato de extração por employee.
