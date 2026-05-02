# 009 — Contrato de extração por employee

Data: 2026-05-02

## Objetivo

Definir o contrato intermediário e o contrato final de extração para transformar um payroll document em registros canônicos por employee, com rastreabilidade e pronto para persistência.

## Por que este contrato é importante

O parser do Docling enxerga o documento inteiro, mas o sistema precisa responder perguntas no nível de:
- employee
- payroll period
- categoria de item
- evidência do valor

Sem um contrato intermediário claro, o extractor tende a misturar:
- cabeçalho global do documento
- dados específicos de um employee
- totais do payslip
- linhas tabulares de earnings/deductions/taxes

Isso dificulta:
- structured output consistente
- validação
- persistência no DynamoDB
- chunking semântico no Pinecone
- respostas com evidência no agente

## Princípio central

O documento entra como `DoclingDocument`, mas a unidade lógica de extração deve ser:

`1 employee × 1 payroll period × 1 canonical payroll record`

Ou seja, mesmo se o PDF tiver múltiplos employees, a saída final deve ser uma lista de registros independentes.

## Camadas do contrato

### Camada A — Entrada do parser

Entrada bruta:
- `DoclingDocument`
- `DocumentMetadata`

Responsabilidade do parser:
- preservar páginas, blocos e tabelas
- identificar possíveis boundaries entre employees
- identificar cabeçalho global
- manter referências de página, bbox e source text

O parser não deve tentar decidir toda a semântica final do documento.

## Camada B — Payload intermediário por employee

Proposta de payload intermediário:

```json
{
  "document_context": {
    "document_id": "doc-2025-03-northbridge-payroll-batch-01",
    "tenant_id": "tenant-northbridge-dev",
    "company_id": "northbridge-manufacturing-llc",
    "company_name": "Northbridge Manufacturing LLC",
    "source_uri": "s3://payroll-dev/paystubs/2025/03/batch-01.pdf",
    "source_type": "pdf_text",
    "payroll_period": "2025-03"
  },
  "employee_candidate": {
    "employee_id": "EMP-1001",
    "employee_name": "Olivia Carter",
    "page_spans": [2, 3]
  },
  "header_fields": [
    {
      "field_name": "payment_date",
      "raw_value": "2025-03-29",
      "page_number": 2,
      "bbox": [110.0, 120.0, 240.0, 140.0],
      "source_text": "Payment Date: 2025-03-29"
    }
  ],
  "tabular_sections": [
    {
      "section_name": "earnings",
      "rows": [
        {
          "raw_label": "Regular Pay",
          "raw_code": "REG",
          "raw_amount": "4200.00",
          "raw_rate": "35.00",
          "raw_quantity": "120.00",
          "page_number": 2,
          "bbox": [90.0, 300.0, 510.0, 325.0],
          "source_text": "REG Regular Pay 120.00 35.00 4200.00"
        }
      ]
    },
    {
      "section_name": "deductions",
      "rows": []
    },
    {
      "section_name": "taxes",
      "rows": []
    }
  ],
  "totals_candidates": [
    {
      "field_name": "gross_pay",
      "raw_value": "4850.00",
      "page_number": 3,
      "bbox": [410.0, 680.0, 540.0, 705.0],
      "source_text": "Gross Pay 4,850.00"
    },
    {
      "field_name": "net_pay",
      "raw_value": "3584.21",
      "page_number": 3,
      "bbox": [410.0, 735.0, 540.0, 760.0],
      "source_text": "Net Pay 3,584.21"
    }
  ],
  "parser_warnings": []
}
```

## Por que usar um payload intermediário

Ele separa duas responsabilidades:

1. parser estruturado
- encontra blocos, linhas, tabelas e evidências
- segmenta o documento por employee

2. extractor semântico
- decide mapeamento final para o schema canônico
- reconcilia labels inconsistentes
- produz output validável

## Camada C — Structured output do extractor

A saída do extractor deve preencher diretamente `CanonicalPayrollRecord`.

Ou seja, o extractor não deve retornar um formato solto. Ele deve retornar algo que já seja validável pelo model canônico.

### Campos obrigatórios mínimos do extractor

- `tenant_id`
- `company_id`
- `company_name`
- `document_id`
- `source_uri`
- `source_type`
- `payroll_period`
- `employee.employee_id`
- `employee.employee_name`

### Campos altamente desejáveis

- `payment_date`
- `pay_period_start`
- `pay_period_end`
- `totals.gross_pay`
- `totals.net_pay`
- listas de `earnings`, `deductions`, `taxes`

### Regra de robustez

Se um campo estiver ausente, o extractor deve:
- preencher o que conseguir
- adicionar evidência quando houver
- registrar warning
- não descartar o record inteiro sem necessidade

## Regras de evidência

Cada valor material precisa apontar para evidência quando possível.

Campos com maior prioridade de evidência:
- employee_id
- employee_name
- payroll_period
- gross_pay
- net_pay
- cada line item monetário

A evidência deve reaproveitar a estrutura:
- `document_id`
- `page_number`
- `bbox`
- `source_text`
- `chunk_id` pode ser nulo nesta fase e preenchido após chunking/indexação

## Ordem recomendada do pipeline

1. `parse(pdf_path)`
   - devolve `DoclingDocument`

2. `segment_employees(doc, metadata)`
   - devolve lista de payloads intermediários por employee

3. `extract_employee_record(payload)`
   - usa structured output/tool calling
   - devolve `CanonicalPayrollRecord`

4. `validate_record(record)`
   - completa agregados simples
   - adiciona warnings

5. `chunk(doc, metadata)`
   - gera chunks para Pinecone

6. `backfill_chunk_ids(record, chunks)`
   - associa `chunk_id` nas evidências quando possível

7. persistência
   - DynamoDB: record canônico e estados operacionais
   - Pinecone: chunks com metadata de retrieval

## Relação com o model antigo `ExtractionResult`

O model atual `shared/models/extraction.py` ainda representa uma visão simplificada baseada em campos soltos.

Para este projeto corporativo, a direção correta é:
- manter compatibilidade temporária se necessário
- migrar o pipeline para `CanonicalPayrollRecord`
- tratar `ExtractionResult` como legado/transitório

## Decisão recomendada para implementação

### Parser
Responsabilidade:
- extrair contexto e candidatos por employee
- preservar tabelas e evidência
- não decidir semântica final além do necessário

### Extractor
Responsabilidade:
- consumir payload por employee
- emitir `CanonicalPayrollRecord`
- classificar itens em earnings/deductions/taxes/etc
- preencher confidence e evidence

### Persistência
Responsabilidade:
- salvar um item por employee por período
- manter idempotência por documento/hash/version

## Exemplo de chave lógica no DynamoDB

Sugestão conceitual:
- `PK = TENANT#<tenant_id>`
- `SK = PAYROLL#<company_id>#<employee_id>#<payroll_period>#<document_id>`

Isso facilita:
- consulta por tenant
- consulta por employee
- versionamento por documento
- múltiplos documentos para o mesmo período

## Critérios de pronto desta etapa

Esta etapa estará boa quando existir:
- contrato intermediário por employee definido
- exemplo JSON salvo no repositório
- extractor com structured output apontando para `CanonicalPayrollRecord`
- plano de migração do model legado documentado

## Próximo passo recomendado

Depois deste contrato, o próximo passo natural é implementar a segmentação por employee e adaptar o extractor para produzir `CanonicalPayrollRecord` em vez de `ExtractionResult`.
