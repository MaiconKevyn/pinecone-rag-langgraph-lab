from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field, model_validator


class FieldConfidence(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class PayrollItemCategory(str, Enum):
    EARNING = "earning"
    DEDUCTION = "deduction"
    TAX = "tax"
    EMPLOYER_CONTRIBUTION = "employer_contribution"
    ADJUSTMENT = "adjustment"


class DocumentSourceType(str, Enum):
    PDF_TEXT = "pdf_text"
    PDF_OCR = "pdf_ocr"
    HRIS_EXPORT = "hris_export"
    UNKNOWN = "unknown"


class EvidenceRef(BaseModel):
    chunk_id: str | None = None
    document_id: str
    page_number: int | None = None
    bbox: list[float] | None = None
    source_text: str | None = None


class CanonicalFieldValue(BaseModel):
    field_name: str
    value_text: str | None = None
    value_number: Decimal | None = None
    value_date: date | None = None
    confidence: FieldConfidence = FieldConfidence.MEDIUM
    evidence: list[EvidenceRef] = Field(default_factory=list)
    extraction_method: Literal["deterministic", "llm", "hybrid"] = "hybrid"


class PayrollLineItem(BaseModel):
    item_id: str = Field(default_factory=lambda: str(uuid4()))
    category: PayrollItemCategory
    code: str | None = None
    name: str
    amount: Decimal
    currency: str = "USD"
    quantity: Decimal | None = None
    rate: Decimal | None = None
    confidence: FieldConfidence = FieldConfidence.MEDIUM
    evidence: list[EvidenceRef] = Field(default_factory=list)


class EmployeeIdentity(BaseModel):
    employee_id: str
    employee_name: str
    department: str | None = None
    job_title: str | None = None
    date_of_birth: date | None = None
    masked_ssn: str | None = None
    home_address: str | None = None
    cost_center: str | None = None
    employment_status: str | None = None


class BankPaymentInfo(BaseModel):
    bank_name: str | None = None
    account_masked: str | None = None
    account_last4: str | None = None
    routing_number_masked: str | None = None
    routing_last4: str | None = None
    account_type: str | None = None
    payment_method: str | None = None


class PayrollTotals(BaseModel):
    gross_pay: Decimal | None = None
    net_pay: Decimal | None = None
    total_earnings: Decimal | None = None
    total_deductions: Decimal | None = None
    total_taxes: Decimal | None = None
    employer_contributions_total: Decimal | None = None


class RegisterTotals(BaseModel):
    total_gross_pay: Decimal | None = None
    total_taxes: Decimal | None = None
    total_deductions: Decimal | None = None
    total_net_pay: Decimal | None = None


class CanonicalPayrollRecord(BaseModel):
    record_id: str = Field(default_factory=lambda: str(uuid4()))
    tenant_id: str
    company_id: str
    company_name: str
    company_segment: str | None = None
    company_country: str | None = None
    source_system: str | None = None
    document_id: str
    source_uri: str
    source_type: DocumentSourceType = DocumentSourceType.UNKNOWN
    payroll_period: str
    pay_group: str | None = None
    currency: str = "USD"
    pay_period_start: date | None = None
    pay_period_end: date | None = None
    payment_date: date | None = None
    employee: EmployeeIdentity
    bank_payment: BankPaymentInfo | None = None
    totals: PayrollTotals = Field(default_factory=PayrollTotals)
    register_totals: RegisterTotals | None = None
    earnings: list[PayrollLineItem] = Field(default_factory=list)
    deductions: list[PayrollLineItem] = Field(default_factory=list)
    taxes: list[PayrollLineItem] = Field(default_factory=list)
    employer_contributions: list[PayrollLineItem] = Field(default_factory=list)
    adjustments: list[PayrollLineItem] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)
    canonical_fields: list[CanonicalFieldValue] = Field(default_factory=list)
    validation_warnings: list[str] = Field(default_factory=list)
    extraction_version: str = "1.0"
    created_at: datetime = Field(default_factory=datetime.utcnow)

    @model_validator(mode="after")
    def validate_totals(self) -> "CanonicalPayrollRecord":
        warnings: list[str] = list(self.validation_warnings)

        earnings_sum = sum((item.amount for item in self.earnings), Decimal("0"))
        deductions_sum = sum((item.amount for item in self.deductions), Decimal("0"))
        taxes_sum = sum((item.amount for item in self.taxes), Decimal("0"))
        employer_sum = sum((item.amount for item in self.employer_contributions), Decimal("0"))

        if self.totals.total_earnings is None and self.earnings:
            self.totals.total_earnings = earnings_sum
        if self.totals.total_deductions is None and self.deductions:
            self.totals.total_deductions = deductions_sum
        if self.totals.total_taxes is None and self.taxes:
            self.totals.total_taxes = taxes_sum
        if self.totals.employer_contributions_total is None and self.employer_contributions:
            self.totals.employer_contributions_total = employer_sum

        if self.totals.gross_pay is not None and self.totals.net_pay is not None:
            if self.totals.net_pay > self.totals.gross_pay:
                warnings.append("net_pay exceeds gross_pay")

        if self.pay_period_start and self.pay_period_end and self.pay_period_start > self.pay_period_end:
            warnings.append("pay_period_start is after pay_period_end")

        self.validation_warnings = warnings
        return self
