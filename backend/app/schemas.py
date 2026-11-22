from datetime import date, datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator
from app.models import MeasurementStatus, Role


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SignupIn(BaseModel):
    organization_name: str = Field(min_length=2, max_length=200)
    full_name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    password: str = Field(min_length=10, max_length=72)

    @field_validator("password")
    @classmethod
    def bcrypt_password_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("password must be at most 72 UTF-8 bytes for bcrypt")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    password: str = Field(min_length=10, max_length=72)

    @field_validator("password")
    @classmethod
    def bcrypt_password_length(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("password must be at most 72 UTF-8 bytes for bcrypt")
        return value
    role: Role = Role.engineer


class UserOut(ORMModel):
    id: UUID
    organization_id: UUID
    full_name: str
    email: EmailStr
    role: Role
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(min_length=1, max_length=80)
    description: str | None = None
    location: str | None = Field(default=None, max_length=300)
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def valid_dates(self):
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class ProjectOut(ORMModel):
    id: UUID
    organization_id: UUID
    name: str
    code: str
    description: str | None
    location: str | None
    start_date: date | None
    end_date: date | None


class BOQCreate(BaseModel):
    item_code: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=500)
    unit: str = Field(min_length=1, max_length=30)
    planned_quantity: Decimal = Field(gt=0, max_digits=18, decimal_places=4)
    unit_rate: Decimal = Field(default=Decimal("0"), ge=0, max_digits=18, decimal_places=2)


class BOQOut(ORMModel):
    id: UUID
    project_id: UUID
    item_code: str
    description: str
    unit: str
    planned_quantity: Decimal
    unit_rate: Decimal


class SiteRecordCreate(BaseModel):
    record_date: date
    weather: str | None = Field(default=None, max_length=120)
    workforce_count: int = Field(default=0, ge=0, le=100000)
    work_performed: str = Field(min_length=1)
    issues: str | None = None


class SiteRecordOut(ORMModel):
    id: UUID
    project_id: UUID
    record_date: date
    weather: str | None
    workforce_count: int
    work_performed: str
    issues: str | None
    created_by_id: UUID


class MeasurementCreate(BaseModel):
    boq_item_id: UUID
    measured_on: date
    dimensions: dict[str, Decimal] = Field(min_length=1)
    location: str | None = Field(default=None, max_length=300)
    description: str | None = None


class MeasurementOut(ORMModel):
    id: UUID
    project_id: UUID
    boq_item_id: UUID
    created_by_id: UUID
    status: MeasurementStatus
    measured_on: date
    location: str | None
    dimensions: dict[str, Decimal]
    quantity: Decimal
    description: str | None
    submitted_at: datetime | None
    reviewed_at: datetime | None
    reviewed_by_id: UUID | None


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=5000)


class CommentOut(ORMModel):
    id: UUID
    measurement_id: UUID
    author_id: UUID
    body: str


class AuditOut(ORMModel):
    id: UUID
    actor_id: UUID
    action: str
    from_status: str | None
    to_status: str | None
    detail: str | None
    occurred_at: datetime


class BillCreate(BaseModel):
    bill_number: str = Field(min_length=1, max_length=80)
    period_start: date
    period_end: date

    @model_validator(mode="after")
    def valid_period(self):
        if self.period_end < self.period_start:
            raise ValueError("period_end must be on or after period_start")
        return self


class BillLineOut(ORMModel):
    id: UUID
    boq_item_id: UUID
    quantity: Decimal
    unit_rate: Decimal
    amount: Decimal


class BillOut(ORMModel):
    id: UUID
    project_id: UUID
    bill_number: str
    period_start: date
    period_end: date
    status: str
    lines: list[BillLineOut]



