from pydantic import BaseModel, Field

from shared.models.extraction import PayrollCategory


class PayrollFieldInput(BaseModel):
    """A single payment line item for one employee."""

    category: PayrollCategory = Field(
        description=(
            "gross_pay=total gross amount before deductions (single entry), "
            "taxes=total tax withholdings (single entry), "
            "deductions=benefits and other deductions (one entry per deduction type), "
            "net_pay=total net amount paid to employee (single entry)"
        )
    )
    name: str = Field(description="Exact label as it appears in the document")
    value: float = Field(description="Numeric value (e.g. USD 6,915.07 → 6915.07)")
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Extraction confidence: 1.0 if value is explicit, <0.7 if inferred or ambiguous",
    )
    evidence_text: str = Field(
        description="Exact text snippet from the document that contains this value"
    )


class EmployeePayrollInput(BaseModel):
    """Payroll data for a single employee within a consolidated register."""

    employee_id: str = Field(description="Employee ID as it appears in the document (e.g. E-1042)")
    employee_name: str = Field(description="Full name of the employee")
    job_title: str | None = Field(default=None, description="Job title if present")
    department: str | None = Field(default=None, description="Department if present")
    fields: list[PayrollFieldInput] = Field(
        description="All payment line items for this employee"
    )


class ConsolidatedPayrollExtractionInput(BaseModel):
    """
    Canonical schema for extracting all employee records from a consolidated payroll register.
    One document → one instance of this schema → N ExtractionResult objects (one per employee).
    """

    company_id: str = Field(description="Company ID as it appears in the document (e.g. COMP-4821)")
    payroll_period: str = Field(description="Reference period in YYYY-MM format")
    currency: str = Field(description="Currency code (e.g. USD)")
    employees: list[EmployeePayrollInput] = Field(
        description="All employees found in this payroll register"
    )
