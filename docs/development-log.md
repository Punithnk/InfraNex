# Development Log

## Phase 0–2 — Environment, application shell and authentication

Completed:
- Initialized Git and React/Vite frontend.
- Created FastAPI backend with SQLite development database and PostgreSQL support.
- Added SQLAlchemy models, Alembic configuration and initial migration.
- Added organization and JWT authentication.
- Added role-based authorization and organization isolation.
- Added Docker Compose for PostgreSQL and the API.

## Phase 3–9 — Core construction workflow

Completed:
- Project management.
- BOQ management.
- Daily site records.
- Private attachment metadata and secure local file storage.
- Deterministic measurement quantity calculations.
- Draft, submitted, approved and correction-requested measurement statuses.
- Submit, approval, correction and audit comment APIs.
- Measurement register and cumulative data endpoints.
- Draft bill generation from approved period measurements.
- Excel and PDF export endpoints.

## Verification

- Backend: 8 pytest cases passing.
- Frontend: production build and lint pass, with one React effect-style lint warning.
- Browser login and project dashboard verified against the running API.

## Remaining deployment work

- Provide production secrets and managed PostgreSQL credentials.
- Configure frontend and backend production URLs.
- Deploy frontend and backend hosting.
- Replace local attachment storage with secure cloud object storage.
- Conduct external pilot security and usability testing.
