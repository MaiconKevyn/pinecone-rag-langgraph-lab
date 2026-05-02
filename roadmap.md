# Roadmap — Pinecone + LangGraph + DynamoDB Payroll RAG

Data: 2026-05-02

## Objetivo do projeto

Construir um agente corporativo de RAG para cenário de HCM/Payroll, com mentalidade de produção, pensando no fluxo ponta a ponta:

- origem dos arquivos em ambiente real
- landing zone e armazenamento bruto
- ingestão e validação
- OCR/parsing quando necessário
- extração estruturada de tabelas (earnings, deductions, taxes)
- chunking e indexação vetorial por employee × período × categoria
- extração estruturada por employee
- persistência operacional e rastreabilidade
- resposta com evidências e controle de estado
- isolamento por tenant e proteção de dados PII

## Visão de arquitetura

### Camadas principais

- S3: landing zone dos documentos brutos
- EventBridge / SQS: desacoplamento e disparo de processamento
- Lambda: tarefas leves e acionamento inicial
- ECS Fargate / AWS Batch: processamento pesado, parsing e OCR mais custoso
- Step Functions: orquestração operacional do pipeline (retries, DLQ, estado de jobs)
- LangGraph: lógica cognitiva do agente (decisões, branches, recuperação)
- DynamoDB: estado operacional, audit trail, idempotência e versionamento
- Pinecone: recuperação semântica e evidências (contexto, não estado)
- Textract: OCR e extração de tabelas quando o PDF não for texto digital confiável
- FastAPI: camada de exposição do agente para sistemas externos

### Divisão de responsabilidades entre orquestradores

Step Functions gerencia o que acontece no pipeline (infra, retries, filas, jobs).
LangGraph gerencia o que o agente decide (branches cognitivos, validação, confiança).
Eles não se substituem — se comunicam via eventos ou chamadas diretas.

## Estratégia de entrega

O roadmap adota uma abordagem de fatia fina (thin slice): validar a lógica do agente localmente antes de construir o pipeline AWS. O cliente vê o agente respondendo perguntas de payroll reais antes de qualquer infraestrutura ser provisionada.

```
Fase 0-1: decisões e contratos
Fase 2: thin slice local funcional (sem AWS)
Fase 3: parsing e chunking estruturado
Fase 4-5: Pinecone + DynamoDB
Fase 6: LangGraph conectado
Fase 7: avaliação e qualidade
Fase 8: pipeline AWS
Fase 9: API, observabilidade e entrega
```

## Roadmap por fases

### Fase 0 — Base conceitual e segurança

Objetivo: consolidar decisões de arquitetura e definir restrições de segurança antes de codar.

Entregáveis:
- plano do projeto documentado
- decisão sobre o papel de cada componente da stack
- mapeamento de dados PII presentes nos documentos de payroll
- definição da estratégia de multi-tenancy (namespace Pinecone + partition key DynamoDB por tenant)
- decisão sobre criptografia em campo para dados sensíveis (salário, CPF, dados bancários)
- definição de política de retenção e descarte (LGPD/GDPR)
- definição do fluxo real da empresa cliente

Artefatos de segurança a fechar nesta fase:
- **threat model**: quem acessa o quê, quais são os vetores de ataque (acesso indevido entre tenants, vazamento de PII em logs, exposição via API), mitigações por vetor
- **classificação de dados**: categorizar cada campo dos documentos (PII, confidencial, interno, público) — essa classificação define o que pode ir para cada sistema e em qual forma
- dados PII não podem ser indexados em texto puro no Pinecone (pseudonimização ou exclusão de metadados sensíveis)
- cada tenant tem namespace exclusivo no Pinecone
- cada tenant tem partition key exclusiva no DynamoDB
- logs não podem conter salários ou identificadores pessoais

Status: em andamento

### Fase 1 — Modelo de dados, contratos e access patterns

Objetivo: definir schema mínimo, o que entra em cada sistema e como será acessado.

Entregáveis:
- schema de ingestão do documento
- schema de metadados para Pinecone (sem PII em campos de filtragem)
- schema de estado para DynamoDB
- contrato de extração por employee
- convenção de IDs, hashes e versionamento
- **access patterns do DynamoDB definidos antes do schema**

Access patterns obrigatórios a definir:
```
GET  estado de ingestão por file_hash
GET  todos os jobs de um tenant em um payroll_period
GET  histórico de versões de uma extração por employee_id
GET  audit trail de um documento por document_id
PUT  idempotência: verificar se file_hash já foi processado
```

Decisões esperadas:
- quais campos são entrada
- quais são derivados
- quais são persistidos
- quais aparecem nos dois sistemas
- quais campos são PII e como são tratados

### Fase 2 — Thin slice local funcional

Objetivo: validar o agente respondendo perguntas de payroll reais antes de qualquer AWS.

Entregáveis:
- PDFs de payroll sintéticos (ou anonimizados) como fixtures
- pipeline local: PDF → parsing → chunking → Pinecone → LangGraph → resposta com evidência
- **Pinecone**: usar índice real de dev (Pinecone não tem modo offline; um mock reduz fidelidade de namespace, filtragem e latência — o índice de dev valida o comportamento real desde o início)
- DynamoDB local (DynamoDB Local ou mock) para estado
- pelo menos 3 perguntas de negócio respondidas com evidência rastreável:
  - qual foi o salário líquido do employee X no período Y?
  - quais impostos foram aplicados?
  - qual documento originou esse valor?

Critério de sucesso:
- o agente responde corretamente com link para a evidência (chunk + página)
- o fluxo é executável em `make run` ou equivalente
- o cliente consegue ver o agente funcionando antes de qualquer infra AWS ser provisionada

### Fase 3 — Parsing, OCR e chunking estruturado

Objetivo: transformar documentos brutos em unidades úteis para recuperação e extração.

Entregáveis:
- leitura de PDFs text-based
- pipeline de OCR quando necessário (Textract)
- **extração de tabelas separada do texto corrido** (Textract Forms/Tables ou pdfplumber)
- segmentação por employee
- chunking por employee × período × categoria (não por janela de tokens genérica)
- identificação de earnings, deductions, taxes e metadata relevante

Decisões críticas para payroll:
- documentos de payroll contêm tabelas estruturadas — chunking por tokens destroi a relação linha × coluna
- cada linha de uma tabela de deductions é um chunk independente com metadados (employee_id, period, category)
- texto corrido (observações, notas) segue chunking semântico normal
- preservar referência de página e bounding box para evidência no output final

Decisões esperadas:
- tamanho de chunk por tipo (tabela vs. texto)
- estratégia de overlap para texto corrido
- como preservar evidências (page_number, bbox, source_document_id)
- como separar múltiplos employees no mesmo documento

### Fase 4 — Indexação no Pinecone

Objetivo: construir a camada de recuperação semântica.

Entregáveis:
- **decisão explícita sobre embedding model** com justificativa
- estratégia de índice por ambiente (dev/staging/prod)
- estratégia de namespace: um namespace por tenant
- metadata de recuperação (sem PII em campos de filtro)
- filtros por tenant, employee_id_hash, payroll_period e document_type

Decisão de embedding model:
- avaliar `text-embedding-3-small` vs. `text-embedding-3-large` vs. Cohere Embed
- critério: recall em documentos financeiros no idioma do cliente
- documentar a escolha e o benchmark mínimo que a justifica

Regras:
- Pinecone guarda contexto e evidência
- Pinecone não guarda estado operacional
- Pinecone não vira repositório transacional
- Pinecone não recebe PII em texto puro nos metadados

### Fase 5 — Persistência operacional no DynamoDB

Objetivo: dar memória operacional ao sistema com os access patterns definidos na Fase 1.

Entregáveis:
- tabela principal de estado modelada pelos access patterns (não pelo schema)
- itens de job, documento e extração
- idempotência por file_hash
- versionamento de pipeline
- audit trail leve
- suporte a reprocessamento

Regras:
- DynamoDB guarda o que aconteceu (estado, histórico, rastreabilidade)
- DynamoDB não substitui Pinecone
- DynamoDB não armazena o PDF completo
- campos PII no DynamoDB são criptografados em campo ou referenciados por hash

### Fase 6 — LangGraph e orquestração do agente

Objetivo: implementar o comportamento inteligente do fluxo.

Entregáveis:
- grafo com estados explícitos
- decisão entre OCR, parsing direto e recuperação
- branch para extração confiável vs. dúvida (confidence score)
- etapa de validação de extração estruturada
- etapa de retorno com evidências (chunk_id, page_number, document_id)

Critérios:
- fluxo controlado e auditável
- checkpoints claros
- recuperação de falhas
- comportamento explicável para o cliente

### Fase 7 — Avaliação e qualidade do RAG

Objetivo: medir e comprovar que o agente responde corretamente.

Entregáveis:
- golden set: conjunto de perguntas + respostas esperadas extraídas de payroll real
- pipeline de avaliação com RAGAS ou framework equivalente
- métricas mínimas: faithfulness, answer relevancy, context recall
- relatório de baseline antes de qualquer tuning
- critério de aceite definido antes da entrega ao cliente

Loop de melhoria — os resultados da avaliação retroalimentam o pipeline:
- context recall baixo → revisar chunking (tamanho, overlap, estratégia de tabelas)
- faithfulness baixo → revisar prompt ou qualidade da extração estruturada
- answer relevancy baixo → revisar embedding model ou estratégia de filtragem no Pinecone
- a avaliação é inútil se não gerar uma ação concreta de melhoria — o relatório é o meio, não o fim

Por que isso é obrigatório:
- o cliente vai perguntar "como você sabe que está certo?"
- sem avaliação, o portfólio não é defensável em entrevista técnica

### Fase 8 — Resposta estruturada e evidências

Objetivo: tornar o agente útil para o negócio.

Entregáveis:
- saída estruturada por employee
- resposta com referência à evidência (page_number, bbox, document_id) — dados pré-computados na Fase 3
- confidence score por campo extraído
- versionamento do resultado
- armazenamento do output final

Perguntas que o sistema deve responder:
- qual foi o salário líquido?
- quais impostos foram aplicados?
- quais descontos existiram?
- qual documento originou esse valor?
- qual versão foi usada?

### Fase 9 — Pipeline AWS

Objetivo: sair do repo local e mover o fluxo validado para infraestrutura real.

Entregáveis:
- bucket S3 com landing zone
- eventos de disparo (EventBridge / SQS)
- função Lambda para início de processamento
- ECS Fargate / AWS Batch para processamento pesado
- Step Functions para orquestração operacional (retries, DLQ, estado de jobs)
- política de versioning e retenção
- isolamento de credenciais por tenant (IAM roles ou Secrets Manager)

Critério de sucesso:
- o sistema aceita arquivos como uma empresa real aceitaria
- o processamento fica desacoplado da origem
- o documento bruto não depende do código local
- o pipeline repete exatamente o que foi validado no thin slice local

### Fase 10 — API, observabilidade e entrega

Objetivo: expor o agente e aproximar o projeto de produção.

Entregáveis:
- FastAPI com endpoints do agente (query, status, reprocess)
- autenticação por tenant (API key ou JWT)
- logging estruturado (sem PII nos logs)
- métricas de processamento (latência, taxa de falha, confidence médio)
- testes unitários e de integração
- reprocessamento idempotente
- documentação de integração para o cliente (como conectar com HRIS existente)

Critério de sucesso:
- o sistema é explicável
- o sistema é reexecutável
- o sistema é observável
- o sistema é defensável em uma entrevista ou apresentação comercial
- o cliente consegue integrar sem depender do consultor

## Sequência recomendada de execução

1. fechar restrições de segurança e multi-tenancy (Fase 0)
2. fechar access patterns do DynamoDB e schema de ingestão (Fase 1)
3. construir thin slice local funcional com PDFs reais (Fase 2)
4. implementar parsing estruturado de tabelas de payroll (Fase 3)
5. decidir embedding model e indexar no Pinecone (Fase 4)
6. implementar persistência operacional no DynamoDB (Fase 5)
7. conectar o LangGraph com branches e evidências (Fase 6)
8. avaliar qualidade com golden set e RAGAS (Fase 7)
9. fechar output estruturado com evidências (Fase 8)
10. mover pipeline para AWS (Fase 9)
11. adicionar API, observabilidade e entrega ao cliente (Fase 10)

## Princípio de decisão

Se uma escolha ajuda a:
- recuperar melhor
- rastrear melhor
- auditar melhor
- reprocessar melhor
- isolar melhor
- proteger dados do cliente

então ela é candidata a entrar no design.

Se ela só adiciona complexidade sem melhorar essas dimensões, deve ser evitada.

## Resultado esperado

No final, este repositório deve mostrar um caso corporativo realista de AI Engineering para HCM/Payroll, com foco em:

- arquitetura sólida
- decisões justificadas
- fluxo ponta a ponta
- rastreabilidade
- separação correta de responsabilidades
- segurança e compliance para dados PII
- qualidade de RAG medida e documentada
- apresentação forte para portfólio e clientes freelance
