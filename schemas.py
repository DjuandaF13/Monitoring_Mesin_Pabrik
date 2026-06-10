from pydantic import BaseModel


class SensorDataCreate(BaseModel):
    v_l2l: float
    i_r: float
    i_s: float
    i_t: float
    kwh: float
    kvarh: float
    cos_phi: float  # <-- PASTIKAN FIELD INI ADA AGAR SINKRON DENGAN MAIN.PY


class RelayCommand(BaseModel):
    status: str
