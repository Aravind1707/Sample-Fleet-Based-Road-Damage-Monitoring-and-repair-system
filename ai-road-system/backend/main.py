from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine
from .routes import auth, vehicle, audit

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Fleet Road Damage Monitoring API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(vehicle.router)
app.include_router(audit.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "road-damage-api"}
