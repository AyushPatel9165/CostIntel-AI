from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

SUPPORTED_CURRENCIES = {"INR", "USD", "GBP", "EUR", "AED", "CAD", "AUD"}
SUPPORTED_REGIONS = {
    "India",
    "United States",
    "United Kingdom",
    "Europe",
    "UAE",
    "Canada",
    "Australia",
    "Global",
}
REGION_ALIASES = {
    "US": "United States",
    "USA": "United States",
    "UK": "United Kingdom",
}
INDIA_CITIES = {
    "Bengaluru",
    "Mumbai",
    "Delhi NCR",
    "Hyderabad",
    "Pune",
    "Chennai",
    "Indore",
    "Ahmedabad",
    "Jaipur",
    "Kolkata",
    "Other",
    "Other cities",
}
VERIFICATION_STATUSES = {"verified", "self_reported", "third_party", "estimated", "unverified"}


def normalize_region(value: str) -> str:
    cleaned = value.strip()
    return REGION_ALIASES.get(cleaned.upper(), cleaned)


class PricingSourceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    source_type: str = Field(default="public_benchmark", max_length=80)
    source_url: Optional[str] = Field(default=None, max_length=500)
    license: Optional[str] = Field(default=None, max_length=120)
    region: str = Field(default="Global", max_length=100)
    currency: str = Field(default="INR", max_length=10)
    collection_date: date
    verification_status: str = Field(default="verified", max_length=50)
    is_demo: bool = False
    notes: Optional[str] = None

    @field_validator("currency")
    @classmethod
    def check_currency(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'. Allowed: {sorted(SUPPORTED_CURRENCIES)}")
        return c

    @field_validator("verification_status")
    @classmethod
    def check_verif(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in VERIFICATION_STATUSES and s != "demo":
            raise ValueError(f"Invalid verification_status '{s}'")
        return s


class PricingSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    source_type: str
    source_url: Optional[str] = None
    license: Optional[str] = None
    region: str
    currency: str
    collection_date: date
    verification_status: str
    is_demo: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class RegionalRateCreate(BaseModel):
    role_code: str = Field(min_length=2, max_length=80)
    source_id: UUID
    region: str
    city: Optional[str] = None
    rate_type: str = Field(pattern="^(employee|freelancer|agency|consulting|enterprise)$")
    currency: str
    unit: str = Field(default="hourly", pattern="^(hourly|annual)$")
    hourly_rate: Optional[Decimal] = Field(default=None, gt=0)
    annual_salary: Optional[Decimal] = Field(default=None, gt=0)
    collection_date: date
    effective_date: date
    expires_at: Optional[date] = None
    verification_status: str = Field(default="verified")
    is_demo: bool = False

    @field_validator("region")
    @classmethod
    def check_region(cls, v: str) -> str:
        norm = normalize_region(v)
        if norm not in SUPPORTED_REGIONS:
            raise ValueError(f"Unsupported region '{norm}'")
        return norm

    @field_validator("currency")
    @classmethod
    def check_currency(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c

    @field_validator("verification_status")
    @classmethod
    def check_verif(cls, v: str) -> str:
        s = v.strip().lower()
        if s not in VERIFICATION_STATUSES:
            raise ValueError(f"verification_status must be one of {sorted(VERIFICATION_STATUSES)}")
        return s


class RegionalRateResponse(BaseModel):
    id: UUID
    role_id: UUID
    role_code: str
    role_name: str
    source_id: UUID
    source_name: str
    source_url: Optional[str] = None
    region: str
    city: Optional[str] = None
    rate_type: str
    currency: str
    unit: str
    hourly_rate: Decimal
    annual_salary: Optional[Decimal] = None
    collection_date: Optional[date] = None
    effective_date: date
    expires_at: Optional[date] = None
    verification_status: str
    is_demo: bool
    updated_at: datetime


class ExchangeRateCreate(BaseModel):
    base_currency: str
    target_currency: str
    rate: Decimal = Field(gt=0)
    rate_timestamp: datetime
    source_name: str = Field(min_length=2, max_length=255)
    source_url: Optional[str] = Field(default=None, max_length=500)
    is_demo: bool = False

    @field_validator("base_currency", "target_currency")
    @classmethod
    def check_curr(cls, v: str) -> str:
        c = v.strip().upper()
        if c not in SUPPORTED_CURRENCIES:
            raise ValueError(f"Unsupported currency '{c}'")
        return c


class ExchangeRateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    base_currency: str
    target_currency: str
    rate: Decimal
    rate_timestamp: datetime
    source_name: str
    source_url: Optional[str] = None
    is_demo: bool
    created_at: datetime


class DatasetInventoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    dataset_type: str = Field(min_length=2, max_length=80)
    source_url: Optional[str] = Field(default=None, max_length=500)
    license: Optional[str] = Field(default=None, max_length=120)
    region: str = Field(default="Global", max_length=100)
    currency: str = Field(default="INR", max_length=10)
    collection_date: date
    record_count: int = Field(ge=0)
    columns: List[str] = Field(default_factory=list)
    target_variable: Optional[str] = Field(default=None, max_length=120)
    unit: str = Field(default="hourly", max_length=60)
    missing_values_count: int = Field(default=0, ge=0)
    data_quality_status: str = Field(default="clean", max_length=50)
    verification_status: str = Field(default="verified", max_length=50)
    is_demo: bool = False
    notes: Optional[str] = None


class DatasetInventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    dataset_type: str
    source_url: Optional[str] = None
    license: Optional[str] = None
    region: str
    currency: str
    collection_date: date
    record_count: int
    columns: List[str]
    target_variable: Optional[str] = None
    unit: str
    missing_values_count: int
    data_quality_status: str
    verification_status: str
    is_demo: bool
    raw_file_path: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ImportRowError(BaseModel):
    row_number: int
    field: str
    error: str


class ImportBatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    template_type: str
    original_filename: str
    stored_file_path: str
    dry_run: bool
    status: str
    total_rows: int
    valid_rows: int
    invalid_rows: int
    row_errors: List[Dict[str, Any]]
    created_at: datetime
