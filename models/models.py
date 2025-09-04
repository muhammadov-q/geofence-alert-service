from sqlalchemy import Column, Integer, String, Float, DateTime, JSON
from geoalchemy2 import Geography
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func


Base = declarative_base()

class Geofence(Base):
    __tablename__ = "geofences"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    center_lat = Column(Float, nullable=False)
    center_lon = Column(Float, nullable=False)
    radius_km = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class DeviceState(Base):
    __tablename__ = "device_states"
    device_id = Column(String, primary_key=True)
    last_state = Column(String, nullable=False)  # 'in' or 'out'
    last_lat = Column(Float)
    last_lon = Column(Float)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class GeoEvent(Base):
    __tablename__ = "geo_events"
    id = Column(Integer, primary_key=True)
    device_id = Column(String, nullable=False)
    event_type = Column(String, nullable=False)  # 'exit' or 'enter'
    lat = Column(Float, nullable=False)
    lon = Column(Float, nullable=False)
    event_time = Column(DateTime(timezone=True), server_default=func.now())
    payload = Column(JSON)
