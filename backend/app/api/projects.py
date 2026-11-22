from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.dependencies import get_current_user, get_project_or_404, require_roles
from app.models import BOQItem, DailySiteRecord, Project, Role, User
from app.schemas import BOQCreate, BOQOut, ProjectCreate, ProjectOut, SiteRecordCreate, SiteRecordOut

router = APIRouter(tags=["projects"])


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Project).filter(Project.organization_id == user.organization_id).order_by(Project.name).all()


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(payload: ProjectCreate, user: User = Depends(require_roles(Role.admin, Role.manager)), db: Session = Depends(get_db)):
    project = Project(organization_id=user.organization_id, **payload.model_dump())
    db.add(project)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Project code already exists in this organization") from exc
    db.refresh(project)
    return project


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_project_or_404(project_id, user, db)


@router.put("/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: UUID, payload: ProjectCreate, user: User = Depends(require_roles(Role.admin, Role.manager)), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    for key, value in payload.model_dump().items():
        setattr(project, key, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Project code already exists in this organization") from exc
    db.refresh(project)
    return project


@router.post("/projects/{project_id}/boq", response_model=BOQOut, status_code=status.HTTP_201_CREATED)
def create_boq(project_id: UUID, payload: BOQCreate, user: User = Depends(require_roles(Role.admin, Role.manager, Role.engineer)), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    item = BOQItem(project_id=project.id, **payload.model_dump())
    db.add(item)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="BOQ item code already exists in this project") from exc
    db.refresh(item)
    return item


@router.get("/projects/{project_id}/boq", response_model=list[BOQOut])
def list_boq(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    return db.query(BOQItem).filter(BOQItem.project_id == project.id).order_by(BOQItem.item_code).all()


@router.post("/projects/{project_id}/site-records", response_model=SiteRecordOut, status_code=status.HTTP_201_CREATED)
def create_site_record(project_id: UUID, payload: SiteRecordCreate, user: User = Depends(require_roles(Role.admin, Role.manager, Role.engineer)), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    record = DailySiteRecord(project_id=project.id, created_by_id=user.id, **payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.put("/boq-items/{item_id}", response_model=BOQOut)
def update_boq_item(item_id: UUID, payload: BOQCreate, user: User = Depends(require_roles(Role.admin, Role.manager, Role.engineer)), db: Session = Depends(get_db)):
    item = (db.query(BOQItem).join(Project, BOQItem.project_id == Project.id)
            .filter(BOQItem.id == item_id, Project.organization_id == user.organization_id).first())
    if item is None:
        raise HTTPException(status_code=404, detail="BOQ item not found")
    for key, value in payload.model_dump().items():
        setattr(item, key, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="BOQ item code already exists in this project") from exc
    db.refresh(item)
    return item


@router.put("/site-records/{record_id}", response_model=SiteRecordOut)
def update_site_record(record_id: UUID, payload: SiteRecordCreate, user: User = Depends(require_roles(Role.admin, Role.manager, Role.engineer)), db: Session = Depends(get_db)):
    record = (db.query(DailySiteRecord).join(Project, DailySiteRecord.project_id == Project.id)
              .filter(DailySiteRecord.id == record_id, Project.organization_id == user.organization_id).first())
    if record is None:
        raise HTTPException(status_code=404, detail="Site record not found")
    if record.created_by_id != user.id and user.role not in (Role.admin, Role.manager):
        raise HTTPException(status_code=403, detail="Only the creator or a manager can edit this record")
    for key, value in payload.model_dump().items():
        setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


@router.get("/projects/{project_id}/site-records", response_model=list[SiteRecordOut])
def list_site_records(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    return db.query(DailySiteRecord).filter(DailySiteRecord.project_id == project.id).order_by(DailySiteRecord.record_date.desc()).all()

