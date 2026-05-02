"""
FastAPI entrypoint for the agent service.
Local dev: use scripts/query_local.py instead.
Production: deployed as ECS Fargate container, exposed via ALB.
"""
from fastapi import FastAPI

app = FastAPI(title="Payroll RAG Agent", version="0.1.0")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/query")
def query(question: str, tenant_id: str):
    # Phase 6: replace with LangGraph agent invocation
    raise NotImplementedError("Phase 6: implement LangGraph agent")
