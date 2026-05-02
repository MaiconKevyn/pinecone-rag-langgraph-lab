from pathlib import Path

from shared.models.document import DocumentMetadata
from shared.models.extraction import ExtractionResult

from .chunker.chunker import chunk
from .extractor.extractor import extract
from .parser.document_parser import parse


def run(pdf_path: Path, metadata: DocumentMetadata) -> list[ExtractionResult]:
    """
    Full ingestion pipeline for a consolidated payroll register.

    Returns one ExtractionResult per employee found in the document.

    Steps:
      1. parse    — Docling converts PDF to DoclingDocument (structure + coordinates preserved)
      2. extract  — LangChain structured output maps each employee to an ExtractionResult
      3. chunk    — HybridChunker splits DoclingDocument into Pinecone-ready chunks
      4. embed    — OpenAI embeddings API vectorizes each chunk          [Phase 4]
      5. index    — Pinecone upsert with tenant namespace and metadata   [Phase 4]
      6. store    — DynamoDB writes DocumentMetadata + ExtractionResults [Phase 5]
    """
    doc = parse(pdf_path)
    extraction_results = extract(doc, metadata)
    chunks = chunk(doc, metadata)

    # Steps 4–6 — Phase 4 and 5: embedder, indexer, store
    # from .embedder.embedder import embed
    # from .indexer.indexer import index
    # from .store.store import store
    #
    # vectors = embed(chunks)
    # chunk_ids = index(chunks, vectors, metadata)
    # _backfill_evidence_chunk_ids(extraction_results, chunk_ids)
    # store(metadata, extraction_results)

    extracted_fields_count = sum(len(result.fields) for result in extraction_results)
    average_confidence = (
        sum(result.overall_confidence for result in extraction_results) / len(extraction_results)
        if extraction_results else 0.0
    )

    print(
        f"[pipeline] parsed {len(chunks)} chunks, "
        f"{len(extraction_results)} employee records, "
        f"{extracted_fields_count} fields extracted"
    )
    print(f"[pipeline] average confidence: {average_confidence:.2%}")

    return extraction_results
