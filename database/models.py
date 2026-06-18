from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class WeatherObservation(Base):
    __tablename__ = 'weather_observations'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    location_name = Column(String(50), nullable=False)
    timestamp = Column(DateTime, nullable=False)
    temperature_c = Column(Float)
    precipitation_mm = Column(Float)
    wind_speed_kmh = Column(Float)
    humidity = Column(Float)

class ExtremeEvent(Base):
    __tablename__ = 'extreme_events'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    event_type = Column(String(50), nullable=False) # e.g., 'Heatwave', 'Flash Flood'
    start_date = Column(DateTime, nullable=False)
    severity_z_score = Column(Float)