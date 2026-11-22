from io import BytesIO
import re
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from openpyxl import Workbook
from app.database import get_db
from app.dependencies import get_current_user
from app.models import DraftBill, Project, BOQItem, User

router = APIRouter(tags=["exports"])


def load_bill(bill_id: UUID, user: User, db: Session) -> DraftBill:
    bill = (db.query(DraftBill).join(Project, DraftBill.project_id == Project.id)
            .options(joinedload(DraftBill.lines)).filter(DraftBill.id == bill_id,
            Project.organization_id == user.organization_id).first())
    if not bill:
        raise HTTPException(status_code=404, detail="Draft bill not found")
    return bill


def safe_filename(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", value)[:80] or "bill"


def excel_text(value: str) -> str:
    return chr(39) + value if value.startswith(("=", "+", "-", "@")) else value


def rows(bill: DraftBill, db: Session):
    output = [("BOQ item", "Description", "Quantity", "Rate", "Amount")]
    for line in bill.lines:
        boq = db.get(BOQItem, line.boq_item_id)
        output.append((excel_text(boq.item_code), excel_text(boq.description), str(line.quantity), str(line.unit_rate), str(line.amount)))
    return output


@router.get("/bills/{bill_id}/export.xlsx")
def export_xlsx(bill_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bill = load_bill(bill_id, user, db)
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Draft bill"
    sheet.append(["InfraNex Draft Bill", excel_text(bill.bill_number)])
    sheet.append(["Period", bill.period_start.isoformat(), bill.period_end.isoformat()])
    sheet.append([])
    for row in rows(bill, db):
        sheet.append(list(row))
    total = sum((line.amount for line in bill.lines), Decimal("0"))
    sheet.append(["", "", "", "Total", str(total)])
    stream = BytesIO()
    workbook.save(stream)
    stream.seek(0)
    return StreamingResponse(stream, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f'attachment; filename="{safe_filename(bill.bill_number)}.xlsx"'})


@router.get("/bills/{bill_id}/export.pdf")
def export_pdf(bill_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bill = load_bill(bill_id, user, db)
    stream = BytesIO()
    pdf = canvas.Canvas(stream, pagesize=letter)
    width, height = letter
    y = height - 48
    pdf.setTitle(f"Draft bill {bill.bill_number}")
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(48, y, f"InfraNex Draft Bill — {bill.bill_number}")
    y -= 24
    pdf.setFont("Helvetica", 10)
    pdf.drawString(48, y, f"Period: {bill.period_start.isoformat()} to {bill.period_end.isoformat()}")
    y -= 32
    for row in rows(bill, db):
        if y < 50:
            pdf.showPage()
            y = height - 48
        text = " | ".join(str(value) for value in row)
        pdf.drawString(48, y, text[:110])
        y -= 18
    total = sum((line.amount for line in bill.lines), Decimal("0"))
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(48, y - 10, f"Total: {total}")
    pdf.save()
    stream.seek(0)
    return StreamingResponse(stream, media_type="application/pdf",
                             headers={"Content-Disposition": f'attachment; filename="{safe_filename(bill.bill_number)}.pdf"'})

