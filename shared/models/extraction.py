import uuid
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class PayrollCategory(str, Enum):
    EARNINGS = "earnings"        # gross pay components (base salary, overtime, bonuses)
    DEDUCTIONS = "deductions"    # benefit and other deductions
    TAXES = "taxes"              # tax withholdings
    NET_PAY = "net_pay"          # total net amount paid to employee
    GROSS_PAY = "gross_pay"      # total gross amount before deductions


class PayrollField(BaseModel):
    category: PayrollCategory
    name: str                    # exact label as it appears in the document
    value: float
    confidence: float            # 0.0 – 1.0
    evidence_chunk_id: str | None = None
    evidence_page: int | None = None
    evidence_bbox: list[float] | None = None  # [x0, y0, x1, y1]


class ExtractionResult(BaseModel):
    extraction_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str
    tenant_id: str
    employee_id: str
    payroll_period: str          # YYYY-MM
    fields: list[PayrollField] = Field(default_factory=list)
    overall_confidence: float = 0.0
    processing_version: str = "1.0"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @property
    def pk(self) -> str:
        return f"TENANT#{self.tenant_id}"

    @property
    def sk(self) -> str:
        return f"EXTRACTION#{self.extraction_id}"

    def net_pay(self) -> float | None:
        matches = [f for f in self.fields if f.category == PayrollCategory.NET_PAY]
        return matches[0].value if matches else None

    def gross_pay(self) -> float | None:
        matches = [f for f in self.fields if f.category == PayrollCategory.GROSS_PAY]
        return matches[0].value if matches else None

    def by_category(self, category: PayrollCategory) -> list[PayrollField]:
        return [f for f in self.fields if f.category == category]
