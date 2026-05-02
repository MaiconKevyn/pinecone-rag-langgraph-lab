# 010 — Corpus-driven schema calibration for `data/hcm_payroll_corpus`

Data: 2026-05-02

## Objetivo

Calibrar o schema canônico com base nos documentos reais de foco do projeto em `data/hcm_payroll_corpus/`.

## Documentos revisados

- `comp-4821_202501.pdf`
- `comp-4821_202502.pdf`
- `comp-4821_202503.pdf`
- `data/hcm_payroll_corpus_manifest.json`
- `data/hcm_payroll_corpus/README.md`

## Conclusão principal

O schema v1 estava conceitualmente correto, mas genérico demais para o corpus-alvo.

Os PDFs reais do corpus mostram um layout bastante estável, com:
- uma única empresa
- um payroll register mensal
- 4 employees por documento
- 1 bloco repetido por employee
- 1 bloco de totais agregados do register
- PII parcialmente mascarada

Portanto, o schema foi refinado para ficar mais fiel ao documento real que será o foco do projeto.

## Estrutura observada no corpus

### Metadados do documento
- `company_name`
- `company_id`
- `segment`
- `country`
- `system`
- `period`
- `pay_date`
- `pay_group`
- `currency`

### Campos por employee
- `employee_id`
- `employee_name`
- `job_title`
- `department`
- `date_of_birth`
- `masked_ssn`
- `home_address`
- `bank_name`
- `routing_number`
- `account_number_masked`
- `account_type`
- `gross_pay`
- `taxes`
- `benefits`
- `other_deductions`
- `net_pay`

### Totais do register
- `total_gross_pay`
- `total_taxes`
- `total_deductions`
- `total_net_pay`

## Refinamentos aplicados no schema

Arquivo alterado:
- `shared/models/canonical_payroll.py`

### EmployeeIdentity
Campos adicionados:
- `date_of_birth`
- `masked_ssn`
- `home_address`

### BankPaymentInfo
Campos adicionados:
- `account_masked`
- `routing_number_masked`
- `account_type`

Observação:
- continuamos preservando `account_last4` e `routing_last4` como estratégia de minimização de PII
- os campos mascarados existem para manter aderência ao corpus e rastreabilidade de extração

### CanonicalPayrollRecord
Campos adicionados:
- `company_segment`
- `company_country`
- `source_system`
- `pay_group`
- `currency`
- `register_totals`

### Novo model
Adicionado:
- `RegisterTotals`

## Decisão de modelagem

A unidade principal continua sendo:
- `1 employee × 1 payroll_period × 1 CanonicalPayrollRecord`

Porém o record agora também pode carregar contexto do documento e totais agregados do register, porque isso aparece explicitamente nos PDFs reais e pode ser útil para:
- auditoria
- validação cruzada
- QA de extração
- respostas com contexto documental

## Regra importante sobre deductions no corpus

Nos documentos deste corpus, `Total Deductions` no nível do register representa:

- `Taxes`
- `Benefits`
- `Other Deductions`

Ou seja, não é apenas dedução voluntária.

Formalmente:
- `total_deductions = total_taxes + benefits + other_deductions`

Isso deve ser respeitado na lógica de validação e persistência.

## Implicação arquitetural

Este corpus não parece ser uma tabela clássica detalhada por rubrica. Ele é mais próximo de um register semi-estruturado com cards repetitivos por employee.

Então a estratégia correta é:
- parser orientado a blocos repetidos
- extração por labels estáveis
- schema canônico com campos explícitos para payroll register
- line items mais genéricos como extensão futura, não como suposição obrigatória deste corpus

## Próximo passo recomendado

Depois desta calibração, o passo natural é alinhar o extractor e o payload intermediário para refletir estes campos reais do corpus, especialmente:
- `segment`
- `country`
- `system`
- `pay_group`
- `date_of_birth`
- `masked_ssn`
- `home_address`
- `account_type`
- `register_totals`
