from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.calculations.quantity import calculate_quantity
from app.database import get_db
from app.dependencies import get_current_user, get_project_or_404, require_roles
from app.models import AuditEvent, BOQItem, Measurement, MeasurementStatus, Project, ReviewComment, Role, User
from app.schemas import AuditOut, CommentCreate, CommentOut, MeasurementCreate, MeasurementOut

router = APIRouter(tags=["measurements"])
REVIEW_ROLES = (Role.admin, Role.manager, Role.reviewer)
WRITE_ROLES = (Role.admin, Role.manager, Role.engineer)


def get_measurement_or_404(measurement_id: UUID, user: User, db: Session) -> Measurement:
    measurement = db.query(Measurement).join(Project, Measurement.project_id == Project.id).filter(Measurement.id == measurement_id, Project.organization_id == user.organization_id).first()
    if measurement is None:
        raise HTTPException(status_code=404, detail="Measurement not found")
    return measurement


def audit(db: Session, measurement: Measurement, user: User, action: str, old: str | None, new: str | None, detail: str | None = None):
    db.add(AuditEvent(organization_id=user.organization_id, project_id=measurement.project_id, measurement_id=measurement.id,
                      actor_id=user.id, action=action, from_status=old, to_status=new, detail=detail))


@router.post("/projects/{project_id}/measurements", response_model=MeasurementOut, status_code=status.HTTP_201_CREATED)
def create_measurement(project_id: UUID, payload: MeasurementCreate, user: User = Depends(require_roles(*WRITE_ROLES)), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    item = db.query(BOQItem).filter(BOQItem.id == payload.boq_item_id, BOQItem.project_id == project.id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="BOQ item not found in this project")
    quantity = calculate_quantity(payload.dimensions)
    data = payload.model_dump()
    data["dimensions"] = {key: str(value) for key, value in payload.dimensions.items()}
    measurement = Measurement(project_id=project.id, created_by_id=user.id, status=MeasurementStatus.draft,
                              quantity=quantity, **data)
    db.add(measurement)
    db.flush()
    audit(db, measurement, user, "created", None, MeasurementStatus.draft.value)
    db.commit()
    db.refresh(measurement)
    return measurement


@router.get("/projects/{project_id}/measurements", response_model=list[MeasurementOut])
def list_measurements(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    return db.query(Measurement).filter(Measurement.project_id == project.id).order_by(Measurement.measured_on.desc()).all()


@router.get("/projects/{project_id}/measurement-register", response_model=list[MeasurementOut])
def measurement_register(project_id: UUID, status_filter: MeasurementStatus | None = None,
                         user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    query = db.query(Measurement).filter(Measurement.project_id == project.id)
    if status_filter:
        query = query.filter(Measurement.status == status_filter)
    return query.order_by(Measurement.measured_on, Measurement.created_at).all()


@router.get("/measurements/{measurement_id}", response_model=MeasurementOut)
def get_measurement(measurement_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_measurement_or_404(measurement_id, user, db)


@router.put("/measurements/{measurement_id}", response_model=MeasurementOut)
def update_measurement(measurement_id: UUID, payload: MeasurementCreate, user: User = Depends(require_roles(*WRITE_ROLES)), db: Session = Depends(get_db)):
    measurement = get_measurement_or_404(measurement_id, user, db)
    if measurement.status not in (MeasurementStatus.draft, MeasurementStatus.correction_requested):
        raise HTTPException(status_code=409, detail="Only draft or correction-requested measurements can be edited")
    if measurement.created_by_id != user.id and user.role not in (Role.admin, Role.manager):
        raise HTTPException(status_code=403, detail="Only the creator or a manager can edit this measurement")
    item = db.query(BOQItem).filter(BOQItem.id == payload.boq_item_id, BOQItem.project_id == measurement.project_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="BOQ item not found in this project")
    old_status = measurement.status.value
    for key, value in payload.model_dump().items():
        if key == "dimensions":
            value = {name: str(factor) for name, factor in value.items()}
        setattr(measurement, key, value)
    measurement.quantity = calculate_quantity(payload.dimensions)
    measurement.status = MeasurementStatus.draft
    measurement.submitted_at = None
    audit(db, measurement, user, "updated", old_status, MeasurementStatus.draft.value)
    db.commit()
    db.refresh(measurement)
    return measurement


@router.post("/measurements/{measurement_id}/submit", response_model=MeasurementOut)
def submit_measurement(measurement_id: UUID, user: User = Depends(require_roles(*WRITE_ROLES)), db: Session = Depends(get_db)):
    measurement = get_measurement_or_404(measurement_id, user, db)
    if measurement.status not in (MeasurementStatus.draft, MeasurementStatus.correction_requested):
        raise HTTPException(status_code=409, detail="Only draft or correction-requested measurements can be submitted")
    if measurement.created_by_id != user.id and user.role not in (Role.admin, Role.manager):
        raise HTTPException(status_code=403, detail="Only the creator or a manager can submit this measurement")
    old_status = measurement.status.value
    measurement.status = MeasurementStatus.submitted
    measurement.submitted_at = datetime.now(timezone.utc)
    audit(db, measurement, user, "submitted", old_status, MeasurementStatus.submitted.value)
    db.commit()
    db.refresh(measurement)
    return measurement


@router.post("/measurements/{measurement_id}/approve", response_model=MeasurementOut)
def approve_measurement(measurement_id: UUID, user: User = Depends(require_roles(*REVIEW_ROLES)), db: Session = Depends(get_db)):
    measurement = get_measurement_or_404(measurement_id, user, db)
    if measurement.status != MeasurementStatus.submitted:
        raise HTTPException(status_code=409, detail="Only submitted measurements can be approved")
    measurement.status = MeasurementStatus.approved
    measurement.reviewed_at = datetime.now(timezone.utc)
    measurement.reviewed_by_id = user.id
    audit(db, measurement, user, "approved", MeasurementStatus.submitted.value, MeasurementStatus.approved.value)
    db.commit()
    db.refresh(measurement)
    return measurement


@router.post("/measurements/{measurement_id}/request-correction", response_model=MeasurementOut)
def request_correction(measurement_id: UUID, payload: CommentCreate, user: User = Depends(require_roles(*REVIEW_ROLES)), db: Session = Depends(get_db)):
    measurement = get_measurement_or_404(measurement_id, user, db)
    if measurement.status != MeasurementStatus.submitted:
        raise HTTPException(status_code=409, detail="Only submitted measurements can be returned for correction")
    measurement.status = MeasurementStatus.correction_requested
    measurement.reviewed_at = datetime.now(timezone.utc)
    measurement.reviewed_by_id = user.id
    db.add(ReviewComment(measurement_id=measurement.id, author_id=user.id, body=payload.body))
    audit(db, measurement, user, "correction_requested", MeasurementStatus.submitted.value, MeasurementStatus.correction_requested.value, payload.body)
    db.commit()
    db.refresh(measurement)
    return measurement


@router.post("/measurements/{measurement_id}/comments", response_model=CommentOut, status_code=status.HTTP_201_CREATED)
def add_comment(measurement_id: UUID, payload: CommentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    measurement = get_measurement_or_404(measurement_id, user, db)
    comment = ReviewComment(measurement_id=measurement.id, author_id=user.id, body=payload.body)
    db.add(comment)
    audit(db, measurement, user, "commented", measurement.status.value, measurement.status.value, payload.body)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/measurements/{measurement_id}/comments", response_model=list[CommentOut])
def list_comments(measurement_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    measurement = get_measurement_or_404(measurement_id, user, db)
    return db.query(ReviewComment).filter(ReviewComment.measurement_id == measurement.id).order_by(ReviewComment.created_at).all()


@router.get("/measurements/{measurement_id}/history", response_model=list[AuditOut])
def measurement_history(measurement_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    measurement = get_measurement_or_404(measurement_id, user, db)
    return db.query(AuditEvent).filter(AuditEvent.measurement_id == measurement.id, AuditEvent.organization_id == user.organization_id).order_by(AuditEvent.occurred_at).all()







