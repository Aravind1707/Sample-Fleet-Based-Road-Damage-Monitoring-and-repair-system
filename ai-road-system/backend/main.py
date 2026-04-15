from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
from .database import Base, engine
from .config import settings
from .routes import auth, vehicle, audit

logger = logging.getLogger(__name__)

app = FastAPI(title="Fleet Road Damage Monitoring API", version="1.0.0")


@app.on_event("startup")
def startup_event():
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        logger.exception("Database initialization failed: %s", exc)
        raise


allowed_origins = [origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()]
if not allowed_origins:
    allowed_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials="*" not in allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(vehicle.router)
app.include_router(audit.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "road-damage-api"}
