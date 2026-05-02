"""
Thin slice local entrypoint for the ingestion pipeline.

Usage:
  python scripts/ingest_local.py data/hcm_payroll_corpus/comp-4821_202501.pdf

Filename convention: <company_id>_<YYYYMM>.pdf
  e.g. comp-4821_202501.pdf → tenant_id=COMP-4821, payroll_period=2025-01
"""
import sys
from pathlib import Path


def parse_filename(stem: str) -> tuple[str, str]:
    """Returns (tenant_id, payroll_period) from filename stem."""
    parts = stem.split("_")
    if len(parts) < 2 or len(parts[1]) != 6 or not parts[1].isdigit():
        raise ValueError(
            f"Filename '{stem}' does not match expected pattern: <company_id>_<YYYYMM>"
        )
    tenant_id = parts[0].upper()                          # comp-4821 → COMP-4821
    payroll_period = f"{parts[1][:4]}-{parts[1][4:]}"    # 202501 → 2025-01
    return tenant_id, payroll_period


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python scripts/ingest_local.py path/to/file.pdf")
        sys.exit(1)

    pdf_path = Path(sys.argv[1])
    if not pdf_path.exists():
        print(f"File not found: {pdf_path}")
        sys.exit(1)

    tenant_id, payroll_period = parse_filename(pdf_path.stem)

    from shared.models.document import DocumentMetadata, DocumentType
    metadata = DocumentMetadata(
        tenant_id=tenant_id,
        payroll_period=payroll_period,
        document_type=DocumentType.CONSOLIDATED_PAYROLL,
        source_uri=str(pdf_path.resolve()),
        file_hash=DocumentMetadata.compute_file_hash(pdf_path.read_bytes()),
    )

    print(f"Starting ingestion: {pdf_path.name}")
    print(f"  tenant:  {tenant_id}")
    print(f"  period:  {payroll_period}")
    print(f"  hash:    {metadata.file_hash[:12]}...")

    from services.ingestion.src.pipeline import run
    results = run(pdf_path, metadata)

    if isinstance(results, list):
        for result in results:
            print(result.model_dump_json(indent=2))
    else:
        print(results.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
