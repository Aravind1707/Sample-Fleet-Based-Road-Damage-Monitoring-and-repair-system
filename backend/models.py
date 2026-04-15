from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, default="viewer")  # admin/manager/vehicle/viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Vehicle(Base):
    __tablename__ = "vehicles"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, unique=True, index=True, nullable=False)
    last_seen = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    gps_points = relationship("GPSPoint", back_populates="vehicle")
    observations = relationship("DamageObservation", back_populates="vehicle")
    routes = relationship("Route", back_populates="vehicle")

class GPSPoint(Base):
    __tablename__ = "gps_points"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"), nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    vehicle = relationship("Vehicle", back_populates="gps_points")

class DamageObservation(Base):
    __tablename__ = "damage_observations"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"), nullable=False)
    segment_id = Column(Integer, ForeignKey("segments.id"), nullable=True)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    severity = Column(String, nullable=False)
    damage_type = Column(String, nullable=False)
    confidence = Column(Float, default=1.0)
    raw_score = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    vehicle = relationship("Vehicle", back_populates="observations")
    segment = relationship("Segment", back_populates="observations")

class Route(Base):
    __tablename__ = "routes"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"), nullable=False)
    start_time = Column(DateTime, default=datetime.utcnow)
    end_time = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    vehicle = relationship("Vehicle", back_populates="routes")
    points = relationship("RoutePoint", back_populates="route", order_by="RoutePoint.sequence")

class RoutePoint(Base):
    __tablename__ = "route_points"
    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"), nullable=False)
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    sequence = Column(Integer, default=0)
    route = relationship("Route", back_populates="points")

class Road(Base):
    __tablename__ = "roads"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    osm_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    segments = relationship("Segment", back_populates="road")

class Segment(Base):
    __tablename__ = "segments"
    id = Column(Integer, primary_key=True, index=True)
    road_id = Column(Integer, ForeignKey("roads.id"), nullable=True)
    lat_key = Column(Float, nullable=False)
    lon_key = Column(Float, nullable=False)
    cumulative_damage = Column(Float, default=0.0)
    repair_priority = Column(String, default="Low")
    last_updated = Column(DateTime, default=datetime.utcnow)
    road = relationship("Road", back_populates="segments")
    observations = relationship("DamageObservation", back_populates="segment")
    complaints = relationship("Complaint", back_populates="segment")

class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(Integer, primary_key=True, index=True)
    segment_id = Column(Integer, ForeignKey("segments.id"), nullable=False)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"), nullable=False)
    severity = Column(String, nullable=False)
    damage_type = Column(String, nullable=False)
    status = Column(String, default="open")  # open/in_progress/closed
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    segment = relationship("Segment", back_populates="complaints")

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    vehicle_id = Column(String, nullable=True)
    segment_id = Column(Integer, nullable=True)
    description = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

class APIToken(Base):
    __tablename__ = "api_tokens"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token_hash = Column(String, nullable=False)
    label = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)
