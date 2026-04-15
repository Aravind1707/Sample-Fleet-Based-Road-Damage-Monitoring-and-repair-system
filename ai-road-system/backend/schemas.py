from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class UserCreate(BaseModel):
    username: str
    password: str
    role: str = "vehicle"


class UserOut(BaseModel):
    id: int
    username: str
    role: str

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class VehicleUpload(BaseModel):
    vehicle_id: str
    lat: float
    lon: float
    severity: float
    length: float = 1.0
    vibration: float = 0.0
    speed: float = 30.0
    road_type: str = "secondary"
    traffic_density: float = 0.5
    timestamp: Optional[datetime] = None


class VehicleUploadResponse(BaseModel):
    segment_id: str
    segment_severity: str
    rdi_score: float
    recommended_action: str
    prediction_7day: Optional[float] = None


class ComplaintOut(BaseModel):
    id: int
    segment_id: str
    damage_score: float
    priority: str
    status: str
    created_at: datetime
    resolved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ComplaintUpdate(BaseModel):
    status: str


class RouteOut(BaseModel):
    id: int
    vehicle_id: str
    start_time: datetime
    end_time: Optional[datetime]

    class Config:
        from_attributes = True


class RoutePointOut(BaseModel):
    lat: float
    lon: float
    timestamp: datetime

    class Config:
        from_attributes = True


class PredictionOut(BaseModel):
    segment_id: str
    current_score: float
    prediction_7day: float
    lstm_next: Optional[float] = None
    severity: str


class AuditLogOut(BaseModel):
    id: int
    event_type: str
    source: str
    details: str
    created_at: datetime

    class Config:
        from_attributes = True


class InferenceResult(BaseModel):
    detections: List[dict]
    damage_detected: bool
    count: int
