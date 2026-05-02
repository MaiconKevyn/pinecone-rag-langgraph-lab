# 007 — Separação de serviços na AWS: ingestão vs. consulta

Data: 2026-05-02

## Pergunta

"Teremos dois serviços na AWS, certo? Um recebe o documento do S3, processa, chunk, embeddings > Pinecone. Outro com LangGraph que é responsável por acessar os dados, certo?"

## Resposta curta

Sim, faz sentido pensar em dois serviços principais com responsabilidades diferentes.

Mas o desenho correto não é apenas "um serviço de ingestão" e "um serviço de consulta" de forma simplista.
A arquitetura mais limpa é separar o sistema em dois fluxos lógicos:

1. Ingestão e indexação
2. Consulta e orquestração do agente

## Fluxo 1 — Ingestão e indexação

Responsabilidade:
- receber o documento do S3
- validar o arquivo
- extrair texto/OCR quando necessário
- segmentar por employee, período e categoria
- gerar chunks e embeddings
- enviar os chunks e metadados para o Pinecone
- persistir estado e rastreabilidade no DynamoDB

Esse fluxo é essencialmente assíncrono e orientado a pipeline.

## Fluxo 2 — Consulta e agente

Responsabilidade:
- receber a pergunta do usuário
- entender a intenção
- consultar o estado e metadados operacionais quando necessário
- recuperar contexto relevante no Pinecone
- montar a resposta com evidências
- aplicar validação e confiança
- devolver a resposta final

Esse fluxo é orientado ao agente e à cognição.

## Onde LangGraph entra

LangGraph pertence principalmente ao segundo fluxo.

Ele é o cérebro operacional da consulta:
- decide quais passos executar
- escolhe entre recuperação, validação ou fallback
- mantém estado da conversa ou da execução
- organiza branches e checkpoints

## E o serviço de ingestão?

O serviço de ingestão não precisa ser LangGraph por padrão.

Ele pode ser composto por:
- Lambda
- ECS Fargate worker
- Step Functions
- job assíncrono

Ou por um pequeno serviço próprio, se a lógica de ingestão for mais complexa.

## Separação recomendada para o projeto

### Serviço A — Ingestion pipeline
- S3 → validação → OCR/parsing → chunking → embedding → Pinecone
- DynamoDB para estado e idempotência

### Serviço B — Agent/query service
- API de consulta
- LangGraph para orquestração do raciocínio
- Pinecone para recuperação
- DynamoDB para estado operacional e auditoria

## Benefício da separação

- reduz acoplamento
- facilita escalar ingestão e consulta de forma independente
- deixa claro o que é pipeline e o que é agente
- melhora observabilidade
- simplifica segurança e permissões
- permite evolução separada

## Regra prática

Se a tarefa envolve:
- ler documento bruto
- transformar conteúdo
- indexar dados

então está no fluxo de ingestão.

Se a tarefa envolve:
- responder perguntas
- recuperar evidência
- decidir branches
- validar resposta

então está no fluxo de consulta/agente.

## Nota importante

Não é obrigatório implementar tudo como "dois microserviços" logo no início.

Para MVP, pode haver uma base única com módulos separados.
Mas conceitualmente, os dois domínios de responsabilidade devem existir desde o design.
