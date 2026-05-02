from pathlib import Path

from docling.datamodel.document import DoclingDocument
from docling.document_converter import DocumentConverter


def parse(pdf_path: Path) -> DoclingDocument:
    """
    Converts a PDF into a structured DoclingDocument.

    Docling preserves table structure, section hierarchy and page coordinates —
    critical for payroll documents where tables carry most of the structured data.
    For scanned PDFs, Docling runs OCR automatically.
    """
    converter = DocumentConverter()
    result = converter.convert(str(pdf_path))
    return result.document
