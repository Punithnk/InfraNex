# Deployment guide

This guide describes a Docker Compose deployment. InfraNex has a PostgreSQL database, FastAPI API, and nginx-served React frontend. It does not create DNS records, certificates, cloud resources, or external credentials.

## 1. Prepare configuration

1. Copy `.env.example` to `.env` on the deployment host.
2. Generate separate high-entropy values outside source control for `POSTGRES_PASSWORD` and `JWT_SECRET_KEY` (at least 32 characters for the JWT secret).
3. Set `APP_ENV=production`, `AUTO_CREATE_SCHEMA=false`, and `CORS_ORIGINS` to the exact HTTPS frontend origins, comma-separated.
4. Set `VITE_API_URL=/api` for same-origin nginx routing.
5. Keep `.env` out of source control and restrict file permissions.

Example format only; replace values locally:

```env
APP_ENV=production
POSTGRES_PASSWORD=<deployment-secret>
JWT_SECRET_KEY=<deployment-secret-at-least-32-characters>
CORS_ORIGINS=https://pilot.example.gov
AUTO_CREATE_SCHEMA=false
VITE_API_URL=/api
```

Do not include wildcard origins in production CORS configuration.

## 2. PostgreSQL migration

Create or start PostgreSQL and apply Alembic migrations before starting the production API:

```powershell
cd C:\Users\punit\Desktop\InfraNex
docker compose up -d db
docker compose run --rm api alembic upgrade head
docker compose run --rm api alembic current
```

For a host-side migration environment:

```powershell
cd C:\Users\punit\Desktop\InfraNex\backend
$env:DATABASE_URL="postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE"
$env:AUTO_CREATE_SCHEMA="false"
.\.venv\Scripts\python.exe -m alembic upgrade head
```

Take a database backup before any migration, then validate migration/revision output and run rollback or recovery tests using a non-production copy.

## 3. Build and start

```powershell
docker compose config
docker compose pull
docker compose build --pull
docker compose up -d
docker compose ps
docker compose logs --tail=100 api frontend db
```

Do not expose PostgreSQL port 5432 unless an operator explicitly requires it. The compose file currently exposes API 8000 and frontend 8080 for local/pilot access; put those behind a TLS reverse proxy or cloud load balancer before Internet exposure.

`UPLOAD_DIR=/app/private_uploads` is backed by the `private_uploads` Docker volume. Back it up with the database backup procedure and restore-test it periodically.

## 4. HTTPS and TLS

Terminate HTTPS at the edge reverse proxy or load balancer. Forward `/api/*` to `api:8000` and `/` to `frontend:80`; preserve `X-Forwarded-Proto`, `Host`, and `X-Forwarded-For`. Redirect HTTP to HTTPS and disable plaintext public listeners. Add a valid certificate for the pilot hostname and renew it before expiry.

CORS is separate from TLS. Set `CORS_ORIGINS=https://pilot.example.gov` (or the actual browser origin) to match the final HTTPS origin exactly. Do not include a trailing slash.

## 5. Deployment smoke checklist

Run each check and record date, operator, and result:

- [ ] `docker compose config` succeeds.
- [ ] PostgreSQL health is running and migrations report the expected Alembic revision.
- [ ] API `https://HOST/api/health` returns `{"status":"ok","service":"infranex-api"}`.
- [ ] Frontend loads over HTTPS; browser console has no CORS or mixed-content errors.
- [ ] Register a disposable pilot organization and log in.
- [ ] Create a disposable project and BOQ item.
- [ ] Create, submit, approve, and list a measurement.
- [ ] Create a draft bill and verify approved quantity and exports.
- [ ] Upload and download an attachment as the owning organization.
- [ ] Confirm a second organization cannot view or download private project data.
- [ ] Export one XLSX and one PDF and open each file.
- [ ] Confirm certificate chain and HTTPS redirect work.
- [ ] Confirm database and attachment backups exist and are restorable.
- [ ] Review API logs and compose health status.
- [ ] Remove disposable pilot data after the smoke test, if required by policy.

## 6. Validation commands

```powershell
cd C:\Users\punit\Desktop\InfraNex
docker compose config

cd backend
.\.venv\Scripts\python.exe -m pytest tests
.\.venv\Scripts\python.exe -m alembic current

cd ..\frontend
npm run lint
npm run build
```

This repository does not assert that these commands have been run against a real external host or that a deployment has occurred.
