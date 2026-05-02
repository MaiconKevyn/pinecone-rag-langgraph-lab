from docling.datamodel.document import DoclingDocument
from langchain_openai import ChatOpenAI

from shared.config.settings import settings
from shared.models.document import DocumentMetadata
from shared.models.extraction import ExtractionResult, PayrollField

from .prompts import SYSTEM_PROMPT, USER_PROMPT
from .schemas import ConsolidatedPayrollExtractionInput
from .validator import validate_against_raw_text


def extract(doc: DoclingDocument, metadata: DocumentMetadata) -> list[ExtractionResult]:
    """
    Extracts one ExtractionResult per employee from a consolidated payroll register.

    Flow:
      1. Export DoclingDocument to Markdown
      2. Call LLM with structured output (ConsolidatedPayrollExtractionInput)
      3. Cross-validate each field's value against raw text
      4. Return one ExtractionResult per employee found in the document
    """
    document_markdown = doc.export_to_markdown()

    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required to run payroll extraction")

    llm = ChatOpenAI(
        model=settings.llm_model,
        api_key=settings.openai_api_key,
        temperature=0,
    )
    structured_llm = llm.with_structured_output(ConsolidatedPayrollExtractionInput)

    extracted: ConsolidatedPayrollExtractionInput = structured_llm.invoke([
        ("system", SYSTEM_PROMPT),
        ("human", USER_PROMPT.format(document_markdown=document_markdown)),
    ])

    results: list[ExtractionResult] = []

    for emp in extracted.employees:
        fields = [
            PayrollField(
                category=f.category,
                name=f.name,
                value=f.value,
                confidence=f.confidence,
                evidence_chunk_id=None,  # populated by indexer after Pinecone upsert
            )
            for f in emp.fields
        ]

        fields = validate_against_raw_text(fields, document_markdown)

        overall_confidence = (
            sum(f.confidence for f in fields) / len(fields) if fields else 0.0
        )

        results.append(ExtractionResult(
            document_id=metadata.document_id,
            tenant_id=metadata.tenant_id,
            employee_id=emp.employee_id,
            payroll_period=metadata.payroll_period,
            fields=fields,
            overall_confidence=round(overall_confidence, 4),
            processing_version=metadata.processing_version,
        ))

    return results
