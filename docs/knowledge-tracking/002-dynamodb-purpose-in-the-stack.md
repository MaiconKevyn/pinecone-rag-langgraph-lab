# 002 — Para que serve o DynamoDB nessa stack?

Data: 2026-05-02

## Pergunta original

"Para que serve o DynamoDB nessa stack? Qual é o propósito? Reflita sobre as possibilidades."

## Resposta curta

Na stack com Pinecone e LangGraph, o DynamoDB não existe para ser o motor de busca nem o repositório principal de conhecimento.

O papel dele é ser a camada operacional e transacional do sistema:
- estado
- rastreabilidade
- versionamento
- idempotência
- auditoria leve
- controle de execução
- retomada de fluxo
- cache de resultados estruturados

## Ideia central

- Pinecone ajuda o agente a lembrar do conteúdo relevante.
- DynamoDB ajuda o sistema a saber o que aconteceu, em que estado está e qual versão vale.

Em outras palavras:
- Pinecone = recuperação semântica
- DynamoDB = memória operacional

## Possibilidades de uso

### 1. Orquestração de jobs

Guardar informações sobre ingestão e processamento:
- job recebido
- job em andamento
- job concluído
- job com erro
- job reprocessado
- número de tentativas

Isso permite controlar o pipeline sem depender apenas da execução em memória.

### 2. Metadata store operacional

Armazenar metadados que descrevem a entidade processada:
- tenant_id
- company_id
- employee_id
- document_id
- file_hash
- source_system
- payroll_period
- processing_version

Esses dados não existem para busca semântica, e sim para controle do sistema.

### 3. Idempotência

Se o mesmo arquivo for enviado duas vezes, o DynamoDB pode registrar o hash e evitar duplicidade.

Isso é importante em payroll/HCM porque documentos podem ser reenviados, corrigidos ou reprocessados.

### 4. Audit trail leve

Registrar:
- quando foi processado
- por qual etapa passou
- qual modelo ou versão do pipeline foi usado
- qual resultado final foi produzido
- se houve falha ou fallback

Isso ajuda a explicar a origem do dado.

### 5. State machine backing store

Como o LangGraph trabalha com fluxo de estados, o DynamoDB pode persistir o estado parcial entre etapas.

Isso permite:
- retomar execução interrompida
- evitar perda de contexto
- auditar transições
- separar decisão de execução

### 6. Result cache

Guardar o resultado estruturado da extração:
- campos do employee
- verbas
- descontos
- impostos
- período
- confiança da extração
- validações feitas

Assim, o sistema não precisa repetir extração a todo momento.

### 7. Multi-tenant control

Em um caso corporativo, o DynamoDB pode separar dados por tenant e manter configurações por cliente:
- limites
- regras
- permissões
- integrações
- versionamento operacional

## O que o DynamoDB não deve fazer

- armazenar PDFs completos
- ser usado como mecanismo de busca semântica
- substituir Pinecone
- virar um repositório genérico sem modelagem
- misturar logs brutos com verdade operacional

## Como pensar a responsabilidade

O DynamoDB responde perguntas como:
- este documento já foi processado?
- qual é o status atual?
- qual versão do pipeline gerou esse resultado?
- qual é o último estado válido?
- qual item precisa ser reprocessado?
- como retomar a execução após falha?

## Exemplo no cenário HCM/Payroll

Imagine um PDF com vários employees de uma mesma empresa.

No Pinecone, os chunks ajudam a recuperar o trecho relevante do employee certo.

No DynamoDB, ficam os registros que dizem:
- qual arquivo chegou
- qual hash ele tem
- se já foi processado
- qual employee foi extraído
- qual resultado final foi consolidado
- qual etapa falhou, se falhou

## Regra prática

Se a informação existe para:
- controlar fluxo
- registrar estado
- manter rastreabilidade
- suportar reprocessamento
- evitar duplicidade

ela tende a ir para o DynamoDB.

Se a informação existe para:
- recuperar contexto
- buscar evidência
- filtrar chunks relevantes
- responder semanticamente

ela tende a ir para o Pinecone.

## Frase de síntese

DynamoDB nessa stack serve para dar memória operacional, controle de fluxo, versionamento e rastreabilidade ao agente, enquanto o Pinecone cuida da recuperação semântica.
