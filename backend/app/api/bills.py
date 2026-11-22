from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.dependencies import get_current_user, get_project_or_404, require_roles
from app.models import BOQItem, DraftBill, DraftBillLine, Measurement, MeasurementStatus, Project, Role, User
from app.schemas import BillCreate, BillOut

router = APIRouter(tags=["draft bills"])


@router.post("/projects/{project_id}/bills", response_model=BillOut, status_code=status.HTTP_201_CREATED)
def create_bill(project_id: UUID, payload: BillCreate, user: User = Depends(require_roles(Role.admin, Role.manager, Role.reviewer)), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    if db.query(DraftBill).filter(DraftBill.project_id == project.id, DraftBill.bill_number == payload.bill_number).first():
        raise HTTPException(status_code=409, detail="Bill number already exists for this project")
    measurements = db.query(Measurement).filter(Measurement.project_id == project.id,
        Measurement.status == MeasurementStatus.approved,
        Measurement.measured_on >= payload.period_start, Measurement.measured_on <= payload.period_end).all()
    quantities: dict[UUID, Decimal] = {}
    for measurement in measurements:
        quantities[measurement.boq_item_id] = quantities.get(measurement.boq_item_id, Decimal("0")) + measurement.quantity
    bill = DraftBill(project_id=project.id, bill_number=payload.bill_number,
        period_start=payload.period_start, period_end=payload.period_end, created_by_id=user.id, status="draft")
    for item_id, quantity in quantities.items():
        item = db.get(BOQItem, item_id)
        amount = (quantity * item.unit_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        bill.lines.append(DraftBillLine(boq_item_id=item.id, quantity=quantity, unit_rate=item.unit_rate, amount=amount))
    db.add(bill)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Bill number already exists for this project") from exc
    return db.query(DraftBill).options(joinedload(DraftBill.lines)).filter(DraftBill.id == bill.id).first()


@router.get("/projects/{project_id}/bills", response_model=list[BillOut])
def list_bills(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    return (db.query(DraftBill).options(joinedload(DraftBill.lines)).filter(DraftBill.project_id == project.id)
            .order_by(DraftBill.created_at.desc()).all())


@router.get("/bills/{bill_id}", response_model=BillOut)
def get_bill(bill_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bill = (db.query(DraftBill).join(Project, DraftBill.project_id == Project.id)
            .options(joinedload(DraftBill.lines)).filter(DraftBill.id == bill_id,
             Project.organization_id == user.organization_id).first())
    if not bill:
        raise HTTPException(status_code=404, detail="Draft bill not found")
    return bill

