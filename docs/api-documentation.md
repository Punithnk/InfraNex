# InfraNex API

FastAPI serves Swagger UI at `/docs` and OpenAPI at `/openapi.json`.

Authentication:
- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`
- `GET /users`
- `POST /users`

Core workflow:
- Projects: `/projects`
- BOQ: `/projects/{project_id}/boq`
- Site records: `/projects/{project_id}/site-records`
- Measurements: `/projects/{project_id}/measurements`
- Register: `/projects/{project_id}/measurement-register`
- Submit/approve/correct/comment/history endpoints under `/measurements/{measurement_id}`
- Attachments: `/projects/{project_id}/attachments`
- Draft bills: `/projects/{project_id}/bills`
- Exports: `/bills/{bill_id}/export.xlsx` and `/bills/{bill_id}/export.pdf`

Private endpoints require a bearer JWT. Organization and project authorization is checked in the backend.
