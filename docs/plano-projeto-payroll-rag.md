# Plano de Projeto — Payroll RAG Agent

## Visão geral

Este repositório vai simular um caso corporativo real de uma empresa de HCM/Payroll.
O objetivo é construir um agente robusto, orientado a produção, capaz de extrair e organizar informações corretas de arquivos de payroll com o apoio de LangGraph, Pinecone e DynamoDB.

A ideia não é apenas "fazer um RAG funcionar".
A proposta é modelar o problema como um sistema de software empresarial, com decisões explícitas sobre:

- arquitetura do agente
- modelagem dos metadados
- estratégia de indexação vetorial
- uso correto de namespaces no Pinecone
- persistência operacional e auditabilidade no DynamoDB
- rastreabilidade de execução e reprocessamento
- trade-offs entre simplicidade, custo, latência e confiabilidade

## Contexto do caso

Estamos atuando como AI Engineer dentro de um cenário semelhante ao de uma empresa de HCM/Payroll.
Os documentos podem incluir:

- holerites / pay slips
- folhas de pagamento consolidadas
- relatórios de proventos e descontos
- arquivos por colaborador
- documentos de ajuste, retroativo, bônus e comissões
- arquivos com múltiplas versões ou reprocessamentos

O sistema precisa responder perguntas como:

- Qual foi o salário líquido do colaborador X no mês Y?
- Houve desconto de imposto em determinado período?
- Quais verbas compuseram o pagamento?
- O documento foi extraído com confiança suficiente?
- Qual versão do arquivo originou aquele dado?
- Quais registros foram reprocessados e por quê?

## Objetivo técnico

Construir um agente que:

1. receba documentos de payroll
2. extraia entidades, campos e estruturas relevantes
3. armazene os dados de forma audível e recuperável
4. recupere contexto com Pinecone quando necessário
5. mantenha estado operacional e histórico no DynamoDB
6. execute etapas de raciocínio com LangGraph de forma controlada
7. permita evolução para um cenário de produto real

## Princípios de implementação

### 1. Pensar como sistema, não como demo

Cada decisão deve responder:
- por que isso existe?
- o que acontece quando falha?
- como isso é observado?
- como isso escala?
- como isso é reprocessado?
- como isso é auditado?

### 2. Dados corporativos exigem rastreabilidade

Em payroll, o dado não é apenas "texto extraído".
Ele precisa ser associado a:
- documento de origem
- cliente/tenant
- colaborador
- competência / período de referência
- versão de processamento
- confiança da extração
- data de ingestão
- versão do pipeline

### 3. O agente precisa ser robusto e crítico

O fluxo deve incluir validação, fallback e checkpoints.
Se uma etapa estiver ambígua ou inconsistente, o sistema deve:
- sinalizar incerteza
- solicitar nova análise
- guardar o estado da falha
- preservar o artefato original

## Arquitetura conceitual

### Fluxo macro

1. Ingestão do arquivo
2. Identificação do tipo de documento
3. Extração estruturada
4. Validação dos dados extraídos
5. Persistência de estado e metadados
6. Indexação vetorial de trechos e entidades relevantes
7. Recuperação via Pinecone quando necessário
8. Resposta final do agente com evidências

### Papel do LangGraph

LangGraph vai orquestrar o fluxo como uma máquina de estados.
Isso é importante porque payroll não deve depender de uma única chamada linear de LLM.
O agente precisa decidir entre caminhos diferentes, por exemplo:

- documento legível vs. documento escaneado
- extração confiável vs. extração duvidosa
- resposta direta vs. necessidade de revisão
- ingestão nova vs. reprocessamento de uma versão anterior

## Estrutura de indexação no Pinecone

A organização do índice precisa refletir o uso corporativo real.
Não vamos tratar o Pinecone apenas como um depósito genérico de embeddings.

### Proposta de índice

Usar um índice principal por domínio funcional, por exemplo:

- `payroll-rag-prod`
- `payroll-rag-staging`
- `payroll-rag-dev`

Isso separa ambientes com clareza e evita misturar dados de teste com dados de validação.

### Quando usar um índice separado

Criar índices diferentes quando houver separação forte de:
- ambiente
- região
- domínio de negócio
- modelo de embedding incompatível
- requisito de isolamento operacional

### Quando NÃO criar múltiplos índices

Evitar um índice por cliente sem motivo forte.
Isso pode gerar fragmentação operacional.
Na maioria dos casos, é melhor usar:
- um índice por ambiente
- namespaces por tenant ou por contexto de negócio

## Estratégia de namespaces

Os namespaces devem refletir a lógica real do negócio e do isolamento dos dados.

### Sugestão principal

Usar namespaces com granularidade controlada:

- `tenant_<tenant_id>`
- `tenant_<tenant_id>_employee_<employee_id>` quando houver necessidade específica de isolamento
- `tenant_<tenant_id>_doc_<document_type>` em cenários de consulta por classe documental
- `tenant_<tenant_id>_period_<YYYY-MM>` para análises temporais controladas

### Regra prática

Namespace deve representar uma fronteira útil de recuperação.
Se a fronteira não melhora recall, segurança, isolamento ou custo, ela não deve existir.

### Evitar

- namespace por arquivo individual, salvo necessidade operacional muito específica
- namespace por prompt ou por fluxo temporário
- excesso de granularidade que dificulta manutenção

### Decisão recomendada para o MVP

Para o primeiro corte, a melhor relação entre simplicidade e controle é:

- 1 índice por ambiente
- 1 namespace por tenant
- metadata filtering para employee_id, document_type, period, source_system e processing_version

Isso mantém a busca eficiente e evita overengineering precoce.

## Lógica de armazenamento no Pinecone

Nem tudo precisa ir para o vetor.

### O que deve ser indexado

- trechos textuais relevantes do documento
- blocos semânticos extraídos do payroll
- evidências para resposta explicável
- resumos por documento ou por seção
- entidades normalizadas quando fizer sentido para recuperação

### O que não deve ser indexado

- campos puramente transacionais que serão consultados melhor em DynamoDB
- dados que exigem precisão exata e consulta direta
- estados internos de workflow
- logs operacionais detalhados

### Princípio

Pinecone é para recuperação semântica.
DynamoDB é para estado, metadados operacionais e rastreabilidade.

## Papel do DynamoDB

O DynamoDB será o sistema de apoio operacional do agente.
Ele não deve ser usado como um repositório de documentos completos, mas como base para:

- estado do processamento
- metadados do documento
- controle de versões
- idempotência
- auditoria leve
- lock de processamento
- checkpoints do workflow
- cache de resultados estruturados

### Entidades prováveis

- `DocumentProcessingJob`
- `DocumentMetadata`
- `ExtractionResult`
- `AgentRunState`
- `TenantConfig`
- `ProcessingEvent`

## Sugestão de modelagem de tabela

### Tabela principal: `PayrollAgentState`

Chaves sugeridas:

- `PK = TENANT#<tenant_id>`
- `SK = <entity_type>#<entity_id>`

Exemplos:

- `PK=TENANT#acme`, `SK=DOC#doc_123`
- `PK=TENANT#acme`, `SK=RUN#run_456`
- `PK=TENANT#acme`, `SK=EMP#emp_789`

### Atributos úteis

- `document_type`
- `source_uri`
- `file_hash`
- `processing_version`
- `status`
- `confidence_score`
- `created_at`
- `updated_at`
- `page_count`
- `language`
- `embedding_namespace`
- `pinecone_index`
- `last_error`

### Índices secundários úteis

- GSI por `status`
- GSI por `document_type`
- GSI por `processing_version`
- GSI por `employee_id`
- GSI por `file_hash` para idempotência

## Por que DynamoDB aqui?

Porque ele resolve bem o que um pipeline corporativo precisa:

- baixa latência
- chaveamento simples
- boa escalabilidade
- modelagem flexível
- suporte a queries por estado e histórico operacional

Ele é mais adequado do que um banco relacional para o estado do agente quando o acesso é orientado por chave e evento.

## Como o agente deve pensar

O agente deve operar como um especialista crítico, não como um chatbot genérico.

Antes de responder, ele deve:
- identificar a intenção
- localizar o documento ou contexto correto
- verificar se há múltiplas versões
- confirmar se a extração tem confiança suficiente
- recuperar evidências relevantes
- consolidar a resposta com rastreabilidade

## Perguntas de engenharia que este projeto precisa responder

1. Como garantir que a extração seja auditável?
2. Como evitar duplicidade de ingestão?
3. Como versionar documentos e reprocessamentos?
4. Como definir a unidade correta de chunking para payroll?
5. Quais campos precisam de consulta exata e quais precisam de recuperação semântica?
6. Quando o agente deve responder direto e quando deve pedir revisão?
7. Como separar dados de cliente, documento e execução?
8. Como manter o sistema simples sem perder robustez?

## Critérios de sucesso

O projeto será considerado forte quando conseguir demonstrar:

- boa estrutura de software
- decisão clara de arquitetura
- metadados bem definidos
- isolamento correto por tenant e ambiente
- uso inteligente de Pinecone e DynamoDB
- rastreabilidade de ponta a ponta
- comportamento confiável do agente

## Próximos passos sugeridos

1. Definir o domain model inicial
2. Definir o schema de metadados do documento
3. Definir a estratégia de chunking para payroll
4. Definir a estrutura do índice Pinecone
5. Definir a tabela DynamoDB e GSIs
6. Desenhar o grafo LangGraph
7. Criar contrato de extração estruturada
8. Planejar teste com documentos sintéticos
9. Implementar observabilidade e logging
10. Documentar decisões e trade-offs no repo

## Decisão de posicionamento do projeto

Este repositório deve ser apresentado como uma base de agente corporativo para payroll, com intenção de produto e não como protótipo acadêmico.

A linguagem do projeto deve refletir isso:
- foco em operação real
- foco em rastreabilidade
- foco em consistência
- foco em decisões arquiteturais justificadas

## Resumo executivo

Estamos construindo um agente de payroll com mentalidade corporativa:

- LangGraph para orquestração
- Pinecone para recuperação semântica
- DynamoDB para estado e metadados
- arquitetura pensada para tenant, versão, auditoria e reprocessamento
- rigor técnico para simular um caso real de HCM/Payroll

O objetivo é que cada escolha no repositório seja explicável, defensável e próxima do que uma equipe de AI Engineering faria em produção.
