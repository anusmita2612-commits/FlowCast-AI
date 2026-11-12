from sqlalchemy import Column, DateTime, Float, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Segment(Base):
    __tablename__ = "segments"

    id = Column(Integer, primary_key=True, index=True)
    road_id = Column(String, unique=True, index=True)
    road_name = Column(String, nullable=True)
    latitude = Column(Float)
    longitude = Column(Float)


class Observation(Base):
    __tablename__ = "observations"

    id = Column(Integer, primary_key=True, index=True)
    road_id = Column(String, index=True)
    timestamp = Column(DateTime)
    traffic_volume = Column(Float)
    avg_speed = Column(Float)
