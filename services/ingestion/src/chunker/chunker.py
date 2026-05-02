import hashlib
import uuid
from dataclasses import dataclass, field

from docling.chunking import HybridChunker
from docling.datamodel.document import DoclingDocument

from shared.models.document import DocumentMetadata


@dataclass
class PayrollChunk:
    chunk_id: str
    text: str
    tenant_id: str
    employee_id_hash: str    # SHA256[:16] — PII never stored in plain text in Pinecone metadata
    payroll_period: str
    document_id: str
    document_type: str
    chunk_type: str          # "table_row" | "text_block"
    page_number: int | None = None
    headings: list[str] = field(default_factory=list)


def chunk(doc: DoclingDocument, metadata: DocumentMetadata) -> list[PayrollChunk]:
    """
    Splits a DoclingDocument into indexed chunks for Pinecone.

    Uses Docling's HybridChunker which respects table boundaries and section structure —
    each table row stays intact as a single chunk rather than being split mid-row.
    """
    employee_id_hash = hashlib.sha256(
        (metadata.employee_id or metadata.document_id).encode()
    ).hexdigest()[:16]

    chunker = HybridChunker()
    raw_chunks = list(chunker.chunk(doc))

    result: list[PayrollChunk] = []
    for raw in raw_chunks:
        if not raw.text.strip():
            continue

        page_number = _extract_page_number(raw)
        headings = list(raw.meta.headings) if raw.meta and raw.meta.headings else []
        chunk_type = "table_row" if _is_table_chunk(raw) else "text_block"

        result.append(PayrollChunk(
            chunk_id=str(uuid.uuid4()),
            text=raw.text,
            tenant_id=metadata.tenant_id,
            employee_id_hash=employee_id_hash,
            payroll_period=metadata.payroll_period,
            document_id=metadata.document_id,
            document_type=metadata.document_type.value,
            chunk_type=chunk_type,
            page_number=page_number,
            headings=headings,
        ))

    return result


def _extract_page_number(chunk) -> int | None:
    if not chunk.meta or not chunk.meta.doc_items:
        return None
    for item in chunk.meta.doc_items:
        if hasattr(item, "prov") and item.prov:
            return item.prov[0].page_no
    return None


def _is_table_chunk(chunk) -> bool:
    if not chunk.meta or not chunk.meta.doc_items:
        return False
    from docling.datamodel.base_models import TableItem
    return any(isinstance(item, TableItem) for item in chunk.meta.doc_items)
