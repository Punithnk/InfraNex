import hashlib
import uuid
from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.config import settings
from app.database import get_db
from app.dependencies import get_current_user, get_project_or_404, require_roles
from app.models import Attachment, Measurement, Project, Role, User

router = APIRouter(tags=["attachments"])


@router.post("/projects/{project_id}/attachments", status_code=status.HTTP_201_CREATED)
async def upload_attachment(project_id: UUID, file: UploadFile = File(...), measurement_id: UUID | None = None,
                            user: User = Depends(require_roles(Role.admin, Role.manager, Role.engineer)), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    if measurement_id:
        measurement = db.query(Measurement).filter(Measurement.id == measurement_id, Measurement.project_id == project.id).first()
        if not measurement:
            raise HTTPException(status_code=404, detail="Measurement not found in this project")
    if not file.filename:
        raise HTTPException(status_code=422, detail="A filename is required")
    contents = await file.read(settings.max_upload_bytes + 1)
    if len(contents) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File exceeds configured upload size limit")
    key = uuid.uuid4().hex
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    target = settings.upload_dir / key
    target.write_bytes(contents)
    attachment = Attachment(project_id=project.id, uploaded_by_id=user.id,
                            original_filename=Path(file.filename.replace("\\", "/")).name[:255], storage_key=key,
                            content_type=file.content_type or "application/octet-stream", size_bytes=len(contents),
                            sha256=hashlib.sha256(contents).hexdigest(), measurement_id=measurement_id)
    db.add(attachment)
    try:
        db.commit()
    except Exception:
        db.rollback()
        target.unlink(missing_ok=True)
        raise
    db.refresh(attachment)
    return {"id": attachment.id, "project_id": attachment.project_id, "measurement_id": attachment.measurement_id,
            "filename": attachment.original_filename, "content_type": attachment.content_type,
            "size_bytes": attachment.size_bytes, "sha256": attachment.sha256, "created_at": attachment.created_at}


@router.get("/projects/{project_id}/attachments")
def list_attachments(project_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, user, db)
    files = db.query(Attachment).filter(Attachment.project_id == project.id).order_by(Attachment.created_at.desc()).all()
    return [{"id": item.id, "project_id": item.project_id, "measurement_id": item.measurement_id,
             "filename": item.original_filename, "content_type": item.content_type,
             "size_bytes": item.size_bytes, "sha256": item.sha256, "created_at": item.created_at} for item in files]


@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    attachment = (db.query(Attachment).join(Project, Attachment.project_id == Project.id)
                  .filter(Attachment.id == attachment_id, Project.organization_id == user.organization_id).first())
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")
    path = settings.upload_dir / attachment.storage_key
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Attachment file is missing")
    return FileResponse(path, media_type="application/octet-stream", filename=attachment.original_filename,
                        headers={"X-Content-Type-Options": "nosniff"})

