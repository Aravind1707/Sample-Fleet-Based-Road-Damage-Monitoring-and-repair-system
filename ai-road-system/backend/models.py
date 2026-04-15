from sqlalchemy import Column, String, Float, Integer, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    role = Column(String, default="vehicle")  # admin, manager, vehicle
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class APIToken(Base):
    __tablename__ = "api_tokens"
    id = Column(Integer, primary_key=True)
    vehicle_id = Column(String, index=True)
    token = Column(String, unique=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Vehicle(Base):
    __tablename__ = "vehicles"
    vehicle_id = Column(String, primary_key=True, index=True)
    status = Column(String, default="active")
    last_seen = Column(DateTime(timezone=True), server_default=func.now())
    gps_data = relationship("GPSData", back_populates="vehicle")
    damage_data = relationship("DamageData", back_populates="vehicle")


class GPSData(Base):
    __tablename__ = "gps_data"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"))
    lat = Column(Float)
    lon = Column(Float)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    vehicle = relationship("Vehicle", back_populates="gps_data")


class Route(Base):
    __tablename__ = "routes"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"))
    start_time = Column(DateTime(timezone=True), server_default=func.now())
    end_time = Column(DateTime(timezone=True), nullable=True)
    points = relationship("RoutePoint", back_populates="route")


class RoutePoint(Base):
    __tablename__ = "route_points"
    id = Column(Integer, primary_key=True, index=True)
    route_id = Column(Integer, ForeignKey("routes.id"))
    lat = Column(Float)
    lon = Column(Float)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    route = relationship("Route", back_populates="points")


class Road(Base):
    __tablename__ = "roads"
    road_id = Column(Integer, primary_key=True, index=True)
    road_name = Column(String)
    geom = Column(Text, nullable=True)


class Segment(Base):
    __tablename__ = "segments"
    segment_id = Column(String, primary_key=True, index=True)
    damage_score = Column(Float, default=0.0)
    road_id = Column(Integer, ForeignKey("roads.road_id"), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class DamageData(Base):
    __tablename__ = "damage_data"
    id = Column(Integer, primary_key=True, index=True)
    vehicle_id = Column(String, ForeignKey("vehicles.vehicle_id"))
    lat = Column(Float)
    lon = Column(Float)
    severity = Column(Float)
    length = Column(Float, default=1.0)
    vibration = Column(Float, default=0.0)
    speed = Column(Float, default=30.0)
    road_type = Column(String, default="secondary")
    traffic_density = Column(Float, default=0.5)
    segment_id = Column(String, ForeignKey("segments.segment_id"), nullable=True)
    rdi_score = Column(Float, default=0.0)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    vehicle = relationship("Vehicle", back_populates="damage_data")


class Complaint(Base):
    __tablename__ = "complaints"
    id = Column(Integer, primary_key=True, index=True)
    segment_id = Column(String, ForeignKey("segments.segment_id"))
    damage_score = Column(Float)
    priority = Column(String, default="Medium")
    status = Column(String, default="open")
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String)
    source = Column(String)
    details = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
