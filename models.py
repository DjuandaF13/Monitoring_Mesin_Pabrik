from sqlalchemy import Column, Integer, Float, String, DateTime
from datetime import datetime
from database import Base


class SensorLog(Base):
    __tablename__ = "sensor_logs"

    id = Column(Integer, primary_key=True, index=True)
    v_l2l = Column(Float)
    i_r = Column(Float)
    i_s = Column(Float)
    i_t = Column(Float)
    kwh = Column(Float)
    kvarh = Column(Float)
    cos_phi = Column(Float)  # <-- PASTIKAN KOLOM INI ADA AGAR TIDAK ERROR
    status = Column(String(50))
    timestamp = Column(DateTime, default=datetime.now)
