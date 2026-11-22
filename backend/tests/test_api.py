import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.config import settings
from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "auto_create_schema", False)
    monkeypatch.setattr(settings, "upload_dir", tmp_path / "private")
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)

    def override_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def register(client, email="admin@example.com", organization="BuildCo"):
    response = client.post("/auth/register", json={"organization_name": organization, "full_name": "Demo Admin", "email": email, "password": "secure-password-123"})
    assert response.status_code == 201, response.text
    result = response.json()
    return {"Authorization": f"Bearer {result['access_token']}"}, result["user"]


def test_auth_projects_and_organization_isolation(client):
    token, _ = register(client)
    assert client.get("/health").json() == {"status": "ok", "service": "infranex-api"}
    openapi = client.get("/openapi.json").json()
    assert openapi["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    form_token = client.post("/auth/token", data={"username": "admin@example.com", "password": "secure-password-123"})
    assert form_token.status_code == 200 and form_token.json()["token_type"] == "bearer"
    project = client.post("/projects", headers=token, json={"name": "Bridge", "code": "BR-01"})
    assert project.status_code == 201
    assert client.get("/projects", headers=token).json()[0]["code"] == "BR-01"
    update = client.put(f"/projects/{project.json()['id']}", headers=token, json={"name": "Bridge Updated", "code": "BR-01"})
    assert update.status_code == 200 and update.json()["name"] == "Bridge Updated"
    other, _ = register(client, "other@example.com", "OtherCo")
    assert client.get("/projects", headers=other).json() == []
    assert client.get(f"/projects/{project.json()['id']}", headers=other).status_code == 404
    assert client.post("/auth/login", json={"email": "admin@example.com", "password": "wrong-password"}).status_code == 401


def test_measurement_workflow_audit_and_bill_exports(client):
    token, _ = register(client)
    assert client.get("/health").json() == {"status": "ok", "service": "infranex-api"}
    openapi = client.get("/openapi.json").json()
    assert openapi["components"]["securitySchemes"]["HTTPBearer"]["scheme"] == "bearer"
    form_token = client.post("/auth/token", data={"username": "admin@example.com", "password": "secure-password-123"})
    assert form_token.status_code == 200 and form_token.json()["token_type"] == "bearer"
    project = client.post("/projects", headers=token, json={"name": "Bridge", "code": "BR-01"}).json()
    project_id = project["id"]
    boq = client.post(f"/projects/{project_id}/boq", headers=token, json={"item_code": "CONC", "description": "Concrete", "unit": "m3", "planned_quantity": "100", "unit_rate": "125.50"})
    assert boq.status_code == 201
    boq_update = client.put(f"/boq-items/{boq.json()['id']}", headers=token, json={"item_code": "CONC", "description": "Structural concrete", "unit": "m3", "planned_quantity": "100", "unit_rate": "125.50"})
    assert boq_update.status_code == 200
    measurement = client.post(f"/projects/{project_id}/measurements", headers=token, json={"boq_item_id": boq.json()["id"], "measured_on": "2026-11-20", "dimensions": {"length": "2.5", "width": "2", "depth": "0.4"}})
    assert measurement.status_code == 201, measurement.text
    assert measurement.json()["quantity"] == "2.0000"
    measurement_id = measurement.json()["id"]
    assert client.post(f"/measurements/{measurement_id}/submit", headers=token).json()["status"] == "submitted"
    assert client.post(f"/measurements/{measurement_id}/approve", headers=token).json()["status"] == "approved"
    history = client.get(f"/measurements/{measurement_id}/history", headers=token)
    assert [event["action"] for event in history.json()] == ["created", "submitted", "approved"]
    assert history.json()[0]["occurred_at"].endswith(("Z", "+00:00"))
    bill = client.post(f"/projects/{project_id}/bills", headers=token, json={"bill_number": "DRAFT-01", "period_start": "2026-11-01", "period_end": "2026-11-30"})
    assert bill.status_code == 201, bill.text
    assert bill.json()["lines"][0]["amount"] == "251.00"
    assert client.get(f"/bills/{bill.json()['id']}/export.xlsx", headers=token).headers["content-type"].startswith("application/vnd.openxmlformats")
    assert client.get(f"/bills/{bill.json()['id']}/export.pdf", headers=token).headers["content-type"] == "application/pdf"


def test_private_upload_and_cross_organization_access(client):
    token, _ = register(client)
    project = client.post("/projects", headers=token, json={"name": "Site", "code": "SITE"}).json()
    upload = client.post(f"/projects/{project['id']}/attachments", headers=token, files={"file": ("photo.txt", b"site evidence", "text/plain")})
    assert upload.status_code == 201, upload.text
    attachment_id = upload.json()["id"]
    assert client.get(f"/attachments/{attachment_id}/download", headers=token).content == b"site evidence"
    other, _ = register(client, "other@example.com", "OtherCo")
    assert client.get(f"/attachments/{attachment_id}/download", headers=other).status_code == 404



def test_correction_workflow_permissions_and_site_records(client):
    admin, _ = register(client)
    project = client.post("/projects", headers=admin, json={"name": "Road", "code": "RD-01"}).json()
    project_id = project["id"]
    boq = client.post(f"/projects/{project_id}/boq", headers=admin, json={"item_code": "EARTH", "description": "Excavation", "unit": "m3", "planned_quantity": "50", "unit_rate": "10"}).json()
    record = client.post(f"/projects/{project_id}/site-records", headers=admin, json={"record_date": "2026-11-21", "workforce_count": 12, "work_performed": "Excavation"})
    assert record.status_code == 201
    assert client.get(f"/projects/{project_id}/site-records", headers=admin).json()[0]["workforce_count"] == 12
    site_update = client.put(f"/site-records/{record.json()['id']}", headers=admin, json={"record_date": "2026-11-21", "workforce_count": 14, "work_performed": "Excavation"})
    assert site_update.status_code == 200 and site_update.json()["workforce_count"] == 14
    measurement = client.post(f"/projects/{project_id}/measurements", headers=admin, json={"boq_item_id": boq["id"], "measured_on": "2026-11-21", "dimensions": {"length": "5", "width": "2", "depth": "1"}}).json()
    engineer = client.post("/users", headers=admin, json={"full_name": "Engineer", "email": "engineer@example.com", "password": "engineer-password-123", "role": "engineer"}).json()
    reviewer = client.post("/users", headers=admin, json={"full_name": "Reviewer", "email": "reviewer@example.com", "password": "reviewer-password-123", "role": "reviewer"}).json()
    engineer_token = {"Authorization": f"Bearer {client.post('/auth/login', json={'email': engineer['email'], 'password': 'engineer-password-123'}).json()['access_token']}"}
    reviewer_token = {"Authorization": f"Bearer {client.post('/auth/login', json={'email': reviewer['email'], 'password': 'reviewer-password-123'}).json()['access_token']}"}
    measurement = client.post(f"/projects/{project_id}/measurements", headers=engineer_token, json={"boq_item_id": boq["id"], "measured_on": "2026-11-21", "dimensions": {"length": "5", "width": "2", "depth": "1"}}).json()
    first_submit = client.post(f"/measurements/{measurement['id']}/submit", headers=engineer_token)
    assert first_submit.status_code == 200, first_submit.text
    assert first_submit.json()["status"] == "submitted"
    assert client.post(f"/measurements/{measurement['id']}/approve", headers=engineer_token).status_code == 403
    correction = client.post(f"/measurements/{measurement['id']}/request-correction", headers=reviewer_token, json={"body": "Please confirm depth."})
    assert correction.status_code == 200 and correction.json()["status"] == "correction_requested"
    assert client.get(f"/measurements/{measurement['id']}/comments", headers=engineer_token).json()[0]["body"] == "Please confirm depth."
    updated = client.put(f"/measurements/{measurement['id']}", headers=engineer_token, json={"boq_item_id": boq["id"], "measured_on": "2026-11-21", "dimensions": {"length": "5", "width": "2", "depth": "1.5"}})
    assert updated.status_code == 200 and updated.json()["status"] == "draft"
    measurement = client.post(f"/projects/{project_id}/measurements", headers=engineer_token, json={"boq_item_id": boq["id"], "measured_on": "2026-11-21", "dimensions": {"length": "5", "width": "2", "depth": "1"}}).json()
    first_submit = client.post(f"/measurements/{measurement['id']}/submit", headers=engineer_token)
    assert first_submit.status_code == 200, first_submit.text
    assert first_submit.json()["status"] == "submitted"
    assert client.post(f"/measurements/{measurement['id']}/approve", headers=reviewer_token).json()["status"] == "approved"



