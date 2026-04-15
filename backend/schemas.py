from pydantic import BaseModel, validator, EmailStr
from typing import Optional, Union
from datetime import datetime

class VehicleData(BaseModel):
    vehicle_id: str
    lat: float
    lon: float
    timestamp: datetime
    speed: Optional[float] = None
    damage_score: float  # 0-1
    severity: Union[str, int, float]
    damage_type: str
    confidence: float = 1.0
    image_b64: Optional[str] = None

    @validator("severity", pre=True)
    def normalize_severity(cls, v):
        if isinstance(v, (int, float)):
            val = float(v)
            if val >= 0.75:
                return "High"
            elif val >= 0.5:
                return "Medium"
            return "Low"
        s = str(v).strip().lower()
        if s in ("high", "3"):
            return "High"
        elif s in ("medium", "2"):
            return "Medium"
        return "Low"

class VehicleDataResponse(BaseModel):
    prediction: float
    growth: float
    segment_id: int
    route_id: int
    severity: str
    action: str
    damage_score: float

class ComplaintUpdate(BaseModel):
    status: Optional[str] = None
    remarks: Optional[str] = None

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str = "viewer"

class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    username: Optional[str] = None
    role: Optional[str] = None

class SegmentPrediction(BaseModel):
    segment_id: int
    predicted_score: float
    severity: str
    action: str
    growth_rate: float

class HotspotResponse(BaseModel):
    cluster_id: int
    center_lat: float
    center_lon: float
    count: int
    avg_damage: float
