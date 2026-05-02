# 005 — Fluxo real de ingestão na AWS: de onde vêm os arquivos e como processar

Data: 2026-05-02

## Pergunta original

"Vamos pensar na stack e processo real em um fluxo da empresa. Nós como AI Engineering, temos que pensar desde o inicio até o fim.

1: de onde está vindo os arquivos? atualmente temos localmente no repo, mas no cenario real, os dados pdf vão ser persistidos em algum local, certo? que tal pensarmos numa stack que usa aws? dados no s3 > e usamos lambda para processar? qual é a alternativa adequada?"

## Resposta curta

Sim: no cenário real, os PDFs não deveriam viver no repositório.

O repositório serve para código, documentação e eventualmente dados sintéticos de teste.
Em produção, os arquivos devem entrar por uma camada de storage/landing zone, tipicamente em AWS S3, e o processamento deve ser orquestrado por eventos e filas, não por um script local.

## Fluxo real recomendado

### 1. Origem dos arquivos

Os arquivos podem vir de:
- upload manual por portal
- exportação de payroll vendor
- integração com HRIS/HCM
- SFTP legado
- e-mail de operação com anexo
- API de parceiro
- job batch de outro sistema interno

### 2. Landing zone em S3

O primeiro destino deve ser um bucket S3 com:
- versioning ativado
- criptografia SSE-KMS
- prefixos por tenant/empresa/período
- bloqueio de acesso público
- tags de classificação e retenção

Exemplo de organização:
- `s3://raw-payroll-landing/tenant=acme/company=northbridge/period=2025-02/...pdf`

### 3. Disparo por evento

Quando o arquivo entra no S3, um evento dispara o pipeline.

Opções:
- S3 Event Notification → SQS
- S3 Event Notification → EventBridge
- S3 Event Notification → Lambda

Para robustez empresarial, o mais saudável costuma ser:
- S3 → EventBridge/SQS → orquestração

Isso desacopla upload de processamento.

### 4. Orquestração do fluxo

O ideal é usar Step Functions ou LangGraph dependendo do tipo de decisão.

- Step Functions: excelente para orquestração operacional, retries, timeouts, branch explícito
- LangGraph: excelente para lógica do agente e decisão cognitiva durante extração/retrieval

Na prática, eles podem coexistir:
- Step Functions controla o pipeline macro
- LangGraph controla a lógica interna do agente

### 5. Processamento

Lambda pode funcionar bem quando:
- o PDF é pequeno/médio
- o processamento é simples
- o tempo de execução fica dentro dos limites da Lambda
- a dependência de runtime é leve

Lambda não é a melhor opção quando:
- há OCR pesado
- há parsing complexo
- há documentos muito grandes
- a extração exige mais memória/tempo
- há muitas bibliotecas nativas

Nesses casos, alternativas melhores são:
- ECS Fargate
- AWS Batch
- container worker acionado por SQS

### 6. Extração de texto/OCR

Se o PDF não for text-based ou tiver baixa qualidade, a camada ideal é:
- Amazon Textract

Se for texto digital legível, pode haver parser direto no worker.

### 7. Persistência operacional

- DynamoDB para estado do job, versionamento, idempotência e auditoria leve
- S3 para armazenamento bruto e artefatos intermediários
- Pinecone para chunks e recuperação semântica

## Arquitetura recomendada para este projeto

### MVP pragmático

- S3 para raw documents
- Lambda para receber evento e iniciar processamento
- Step Functions para orquestrar etapas
- DynamoDB para estado
- Pinecone para indexação vetorial
- Textract opcional para OCR

### Versão mais robusta

- S3 raw zone
- SQS como buffer
- ECS Fargate workers para parsing e extração
- Step Functions para orquestração
- DynamoDB para jobs e audit trail
- Pinecone para retrieval
- Textract para OCR

## Decisão prática

Para um projeto de portfólio com cara corporativa, a melhor narrativa é:

- arquivos entram em S3
- evento aciona o pipeline
- orquestração controla as etapas
- worker extrai e normaliza
- DynamoDB guarda estado e resultado
- Pinecone guarda chunks e evidências

## Por que essa abordagem é boa

- separa armazenamento bruto de processamento
- evita acoplamento ao repositório local
- representa um fluxo real de empresa
- facilita reprocessamento
- facilita auditoria
- escala melhor do que um script único

## Quando Lambda é suficiente

Lambda é suficiente se:
- os PDFs forem pequenos
- a lógica for previsível
- o processamento for leve
- a maioria das ações for I/O e não CPU pesada

## Quando Lambda não é suficiente

Migrar para container worker/Fargate se:
- os documentos forem grandes
- o OCR for frequente
- houver muitos passos de parsing
- houver chamadas longas a modelos/LLMs
- a execução precisar de mais controle de ambiente

## Frase de referência

S3 é a landing zone do documento.
Lambda pode iniciar e executar passos simples.
Step Functions ou LangGraph orquestram a inteligência do fluxo.
DynamoDB guarda estado.
Pinecone guarda evidência recuperável.

## Próxima decisão útil

A próxima nota natural é definir o desenho completo do pipeline em blocos:
- ingestão
- validação
- OCR/parsing
- chunking
- embedding
- indexação
- extração estruturada
- auditoria
