import hashlib
import uuid
from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    PAYSLIP = "payslip"
    CONSOLIDATED_PAYROLL = "consolidated_payroll"
    ADJUSTMENT = "adjustment"
    BONUS = "bonus"
    RETROACTIVE = "retroactive"
    UNKNOWN = "unknown"


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REPROCESSING = "reprocessing"


class DocumentMetadata(BaseModel):
    document_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tenant_id: str
    employee_id: str | None = None   # None for consolidated registers (multiple employees per doc)
    payroll_period: str              # YYYY-MM
    document_type: DocumentType
    source_uri: str                  # S3 key or local path
    file_hash: str                   # SHA256 — used for idempotency
    processing_version: str = "1.0"
    status: ProcessingStatus = ProcessingStatus.PENDING
    confidence_score: float | None = None
    page_count: int | None = None
    language: str = "pt-BR"
    embedding_namespace: str | None = None
    pinecone_index: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_error: str | None = None

    @property
    def pk(self) -> str:
        return f"TENANT#{self.tenant_id}"

    @property
    def sk(self) -> str:
        return f"DOC#{self.document_id}"

    def as_dynamodb_item(self) -> dict[str, Any]:
        return {
            **self.model_dump(mode="json"),
            "pk": self.pk,
            "sk": self.sk,
        }

    @classmethod
    def compute_file_hash(cls, content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()


class IngestionJob(BaseModel):
    job_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    tenant_id: str
    document_id: str
    status: ProcessingStatus = ProcessingStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    error: str | None = None

    @property
    def pk(self) -> str:
        return f"TENANT#{self.tenant_id}"

    @property
    def sk(self) -> str:
        return f"JOB#{self.job_id}"

    def as_dynamodb_item(self) -> dict[str, Any]:
        return {
            **self.model_dump(mode="json"),
            "pk": self.pk,
            "sk": self.sk,
        }
