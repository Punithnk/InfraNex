from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import Base, engine
from app import models
from app.api import attachments, auth, bills, exports, measurements, projects


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.app_env.lower() in {"production", "prod"} and (settings.jwt_secret_key == "change-this-development-secret-before-deploying" or len(settings.jwt_secret_key) < 32):
        raise RuntimeError("Set JWT_SECRET_KEY to a unique secret of at least 32 characters in production")
    if settings.app_env.lower() in {"production", "prod"} and settings.auto_create_schema:
        raise RuntimeError("Set AUTO_CREATE_SCHEMA=false and apply Alembic migrations in production")
    # Convenient zero-setup schema for local SQLite; deployments should run `alembic upgrade head`.
    if settings.auto_create_schema:
        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, description="Construction execution and infrastructure project controls API", version="0.1.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])
for router in (auth.router, projects.router, measurements.router, attachments.router, bills.router, exports.router):
    app.include_router(router)


@app.get("/health", tags=["system"])
def health_check():
    return {"status": "ok", "service": "infranex-api"}



