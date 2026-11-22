# Pilot setup and operating checklist

No external credentials or pilot host is assumed. Complete each item for the target pilot environment before inviting users.

## Ownership and readiness

- [ ] Pilot owner and operational contact identified.
- [ ] Participating organizations and test users approved.
- [ ] Pilot scope, start/end dates, data-retention policy, and rollback owner documented.
- [ ] Support channel and escalation path published.
- [ ] Database and private attachment backup/restore procedure tested.
- [ ] Secrets, certificate, DNS, and infrastructure owners identified.
- [ ] No real credentials, personal secrets, or production source data are placed in `.env` or repository files.

## Environment setup

- [ ] Copy `.env.example` to `.env` on the deployment host.
- [ ] Set strong unique database and JWT secrets locally.
- [ ] Set `APP_ENV=production` and `AUTO_CREATE_SCHEMA=false`.
- [ ] Set exact HTTPS `CORS_ORIGINS` values; no wildcard or trailing slash.
- [ ] Set `VITE_API_URL=/api` when nginx routes through `/api/`.
- [ ] Run `docker compose config` and review resolved variables.
- [ ] Start PostgreSQL and run `docker compose run --rm api alembic upgrade head`.
- [ ] Start all services and verify compose health status.
- [ ] Configure HTTPS, HTTP redirect, DNS, certificate renewal, and firewall rules.

## Functional pilot tests

- [ ] Organization registration and login work.
- [ ] User can create/list/update an organization project.
- [ ] BOQ item creation, editing, and quantity/rate validation work.
- [ ] A positive-dimension measurement produces the expected four-decimal quantity.
- [ ] Submit, approve, correction, and audit history flows work for authorized roles.
- [ ] Draft bill includes only approved measurements and exports match the browser preview.
- [ ] XLSX and PDF downloads are readable and contain only authorized project data.
- [ ] Private attachment upload/download works; direct public URL access is not available.
- [ ] Cross-organization requests return not found/unauthorized and do not disclose data.

## Security, operations, and data

- [ ] JWT secret is unique, secret length is at least 32 characters, and it will not rotate unexpectedly.
- [ ] Database and attachment volumes are persistent and included in backup jobs.
- [ ] Database and private volume restoration was tested against disposable data.
- [ ] Logs exclude secrets and passwords; access to logs is restricted.
- [ ] API, database, and frontend health/status pages are monitored.
- [ ] Disk capacity and attachment limits are monitored.
- [ ] Certificate expiry alert is configured.
- [ ] Pilot users are told that data is for pilot use and to avoid sensitive production uploads.

## Go/no-go

- [ ] Security smoke checks pass.
- [ ] HTTPS and CORS pass in supported browsers.
- [ ] Core workflow passes from registration through bill export.
- [ ] Backup, rollback, and operator runbooks are available.
- [ ] Known risks are accepted in writing by the pilot owner.

## Known risks

- No authentication MFA or centralized identity-provider integration is implemented.
- Password-bearing login flows depend on TLS and a strong JWT secret; credentials must not be sent over plaintext HTTP.
- CORS protects browser calls but is not a substitute for server authorization or network controls.
- JWTs expire according to `ACCESS_TOKEN_EXPIRE_MINUTES`; users must reauthenticate after expiry.
- Attachments use private storage, but Docker volumes do not automatically replicate or back up; restore procedures are required.
- PostgreSQL and private-volume snapshots must be coordinated to prevent data mismatch.
- The initial SQLite migration path is suitable for local development, not multi-instance production deployment.
- CORS and frontend API URL settings are build/runtime configuration; changed origins require a rebuild/redeployment.
- The compose API port and frontend port are not a complete Internet gateway or TLS solution.
- Export, PDF, Excel, and file-size behavior need pilot-scale and browser testing before broad rollout.
- Role permissions and tenant isolation should be retested whenever endpoints or models change.
- No formal disaster recovery, RPO/RTO, uptime SLA, log retention, or security incident process is included in V0.1.
