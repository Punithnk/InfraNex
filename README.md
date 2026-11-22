# InfraNex V0.1

InfraNex provides project execution workflows for construction teams. V0.1 includes a React/Vite frontend and a FastAPI backend with tenant-scoped accounts, project and BOQ management, daily site records, private attachments, quantity measurements and approvals, audit history, measurement registers, and draft bill exports.

## Run the API locally

```powershell
cd C:\Users\punit\Desktop\InfraNex\backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

The local default is SQLite at `backend/infranex.db`. Swagger is available at http://127.0.0.1:8000/docs. Register at `POST /auth/register`, authorize Swagger with the returned bearer token, then create projects and BOQ items. See [backend/README.md](backend/README.md) for all configuration and API behavior.

## PostgreSQL and Docker Compose

From the repository root, copy `.env.example` to `.env`, set unique `JWT_SECRET_KEY` and `POSTGRES_PASSWORD` values, then run:

```powershell
docker compose config
docker compose up --build
```

Frontend is at http://localhost:8080, API at http://localhost:8000, and PostgreSQL is reachable only within the Compose network. Compose persists PostgreSQL and private attachments in named volumes.

For production, set `APP_ENV=production`, `AUTO_CREATE_SCHEMA=false`, and exact HTTPS `CORS_ORIGINS`. Before starting the API:

```powershell
docker compose up -d db
docker compose run --rm api alembic upgrade head
docker compose run --rm api alembic current
```

See [DEPLOYMENT.md](DEPLOYMENT.md) for HTTPS/TLS, backups, migration, and smoke procedures, and [PILOT_CHECKLIST.md](PILOT_CHECKLIST.md) for rollout gates.

Run backend tests:

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests
```
