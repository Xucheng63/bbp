from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from .database import Base

class RunClient(Base):
    __tablename__ = "run_client"
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, unique=True, index=True, nullable=False)
    client_name = Column(String, index=True, nullable=False)
    timeseries = relationship("RunTimeSeriesData", back_populates="run", cascade="all, delete-orphan")

class RunTimeSeriesData(Base):
    __tablename__ = "run_time_series_data"
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, ForeignKey("run_client.run_id", ondelete="CASCADE"), index=True, nullable=False)
    time = Column(DateTime, index=True, nullable=False)
    parameter = Column(String, index=True, nullable=False)
    value = Column(Float, nullable=False)
    units = Column(String, nullable=True)
    run = relationship("RunClient", back_populates="timeseries")
    __table_args__ = (UniqueConstraint("run_id", "time", "parameter", name="uq_rtsp"),)
