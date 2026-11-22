# InfraNex backend

Install dependencies and run the local API (SQLite is created automatically):

```powershell
cd C:\Users\punit\Desktop\InfraNex\backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Swagger UI is at http://127.0.0.1:8000/docs. Register an organization at `POST /auth/register`, then use the returned bearer token. Passwords require at least 10 characters and are limited to bcrypt's 72-byte input maximum. `POST /projects/{id}/measurements` computes quantity as the product of supplied positive dimensions, rounded to four decimal places; only approved measurements enter generated draft bills.

Set environment variables from `.env.example` for deployments. PostgreSQL is supported with `DATABASE_URL=postgresql+psycopg://user:password@host:5432/infranex`. Run schema migrations with `alembic upgrade head`; local SQLite defaults to automatic table creation. Attachments are stored outside static/public paths in `UPLOAD_DIR`; use a durable private volume and backups in production. Set a high-entropy `JWT_SECRET_KEY`, configure explicit `CORS_ORIGINS`, and use TLS when deploying.

Start local PostgreSQL with `docker compose up -d db` from the repository root. Apply migrations and start the stack with:

```powershell
cd C:\Users\punit\Desktop\InfraNex
docker compose config
docker compose up -d db
docker compose run --rm api alembic upgrade head
docker compose run --rm api alembic current
docker compose up --build
```

For host-side PostgreSQL migrations, set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE` and `AUTO_CREATE_SCHEMA=false`, then run `alembic upgrade head` from `backend`. Take database and private-upload backups before every migration. Inspect generated revisions before deployment and test upgrades/downgrades against a disposable database.

Run tests with `.venv\Scripts\python.exe -m pytest tests` from `backend`; validate the frontend with `npm run lint` and `npm run build` from `frontend`. See `../DEPLOYMENT.md` and `../PILOT_CHECKLIST.md`.
