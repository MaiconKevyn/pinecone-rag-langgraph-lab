# 008 — Canonical payroll schema v1

Data: 2026-05-02

## Objetivo

Definir um schema canônico estável para payroll/HCM, desacoplando o formato variável do PDF do formato final que o sistema usa internamente.

## Por que isso existe

Cada documento pode vir com:
- labels diferentes
- ordem diferente
- tabelas diferentes
- campos ausentes ou redundantes
- layouts diferentes por vendor

O schema canônico garante que a saída do sistema seja consistente mesmo quando a entrada não é.

## Estratégia recomendada

### Camada 1 — Document understanding
Usar Docling para:
- extrair texto
- preservar estrutura
- capturar tabelas
- manter contexto de blocos e relações

### Camada 2 — Normalização determinística
Usar regras para:
- employee_id
- payroll_period
- gross/net pay
- códigos e labels recorrentes
- seções tabulares claras

### Camada 3 — Structured extraction
Usar tool calling / structured output para preencher o schema canônico quando houver:
- ambiguidade
- labels inconsistentes
- necessidade de reconciliação
- mapeamento semântico entre layouts diferentes

### Camada 4 — Validação
Depois da extração:
- conferir consistência básica
- checar presença de campos obrigatórios
- registrar warnings em vez de perder o resultado

## Estrutura do schema v1

O schema canônico foi modelado em:
- `shared/models/canonical_payroll.py`

### Entidades principais

- `CanonicalPayrollRecord`
- `EmployeeIdentity`
- `BankPaymentInfo`
- `PayrollTotals`
- `PayrollLineItem`
- `CanonicalFieldValue`
- `EvidenceRef`

## O que o schema captura

### Cabeçalho do documento
- tenant
- company
- document_id
- source_uri
- source_type
- payroll_period
- pay_period_start
- pay_period_end
- payment_date

### Identidade do employee
- employee_id
- employee_name
- department
- job_title
- cost_center
- employment_status

### Pagamento
- bank_name
- account_last4
- routing_last4
- payment_method

### Totais
- gross_pay
- net_pay
- total_earnings
- total_deductions
- total_taxes
- employer_contributions_total

### Itens detalhados
Separados em listas:
- earnings
- deductions
- taxes
- employer_contributions
- adjustments

Cada item pode conter:
- category
- code
- name
- amount
- currency
- quantity
- rate
- confidence
- evidence

### Evidência e rastreabilidade
Cada campo relevante pode apontar para:
- chunk_id
- document_id
- page_number
- bbox
- source_text

## Decisões de design

### 1. Evidência é parte do schema
O sistema não deve só responder “qual é o valor”, mas também “de onde veio esse valor”.

### 2. PII sensível deve ser minimizada
No schema canônico, para conta bancária e routing number, guardar apenas sufixos como `last4` quando possível.

### 3. Tool calling não substitui parsing determinístico
O LLM entra para consolidar e reconciliar, não para extrair tudo sozinho.

### 4. Warnings são melhores que descarte silencioso
O schema inclui `validation_warnings` para manter auditabilidade quando houver inconsistência.

## Regras iniciais de validação

O modelo atual já trata regras simples:
- preencher totais agregados a partir das listas quando fizer sentido
- alertar se `net_pay > gross_pay`
- alertar se `pay_period_start > pay_period_end`

## Como isso encaixa na arquitetura

- Docling entende o documento
- parser/chunker estruturam por employee × período × categoria
- tool calling preenche o schema canônico
- validação registra warnings
- DynamoDB persiste o resultado canônico
- Pinecone persiste chunks e evidências para retrieval

## Próximo passo recomendado

Agora o passo natural é definir o contrato de saída por employee usando esse schema em:
- parser intermediário
- extractor via structured output
- persistência no DynamoDB
- resposta do agente com evidências
