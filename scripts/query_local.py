"""
Thin slice local entrypoint for the agent.

Usage:
  python scripts/query_local.py "What is the net pay for E-1042 in January 2025?" --tenant COMP-4821
  python scripts/query_local.py "What taxes were withheld for Sophia Nguyen?" --tenant COMP-4821
  python scripts/query_local.py "What is the total net pay for all employees in 2025-01?" --tenant COMP-4821
"""
import argparse
import sys


def main() -> None:
    parser = argparse.ArgumentParser(description="Query the Payroll RAG Agent locally")
    parser.add_argument("question", type=str, help="Question to ask the agent")
    parser.add_argument("--tenant", type=str, default="COMP-4821", help="Tenant ID")
    args = parser.parse_args()

    print(f"Question: {args.question}")
    print(f"Tenant:   {args.tenant}")
    print()

    # Phase 6: replace with LangGraph agent call
    # from services.agent.src.graph.agent import invoke
    # result = invoke(question=args.question, tenant_id=args.tenant)
    # print(result)

    print("Agent not yet implemented — complete Phases 3–6 first.")
    print("Next step: install dependencies and run make ingest FILE=data/hcm_payroll_corpus/comp-4821_202501.pdf")


if __name__ == "__main__":
    main()
