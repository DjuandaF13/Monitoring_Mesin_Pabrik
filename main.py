from fastapi import FastAPI, Depends, Query
from fastapi.responses import HTMLResponse, FileResponse
from sqlalchemy.orm import Session
import models, schemas
from database import engine, get_db
import csv
from datetime import datetime, timedelta
import collections

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Monitoring Mesin Pabrik API")


class AggregatedLog:
    def __init__(self, timestamp, i_r, i_s, i_t, v_l2l, cos_phi, kwh, status):
        self.timestamp = timestamp
        self.i_r = i_r
        self.i_s = i_s
        self.i_t = i_t
        self.v_l2l = v_l2l
        self.cos_phi = cos_phi
        self.kwh = kwh
        self.status = status


@app.post("/api/sensor", response_model=schemas.RelayCommand)
def terima_data_sensor(data: schemas.SensorDataCreate, db: Session = Depends(get_db)):
    max_ampere = max(data.i_r, data.i_s, data.i_t)

    if max_ampere < 200.0:
        status_mesin = "Hijau"
    elif 200.0 <= max_ampere < 420.0:
        status_mesin = "Kuning"
    else:
        status_mesin = "Merah"

    data_terakhir = (
        db.query(models.SensorLog).order_by(models.SensorLog.id.desc()).first()
    )
    kwh_akumulasi = 0.0 if data_terakhir is None else data_terakhir.kwh

    kw_sekarang = (1.732 * data.v_l2l * max_ampere * data.cos_phi) / 1000
    kwh_bertambah = kw_sekarang * (3.0 / 3600.0)

    kwh_total_baru = kwh_akumulasi + kwh_bertambah
    kvarh_total_baru = (data_terakhir.kvarh if data_terakhir else 0.0) + (
        kwh_bertambah * 0.2
    )

    db_log = models.SensorLog(
        v_l2l=data.v_l2l,
        i_r=data.i_r,
        i_s=data.i_s,
        i_t=data.i_t,
        kwh=round(kwh_total_baru, 4),
        kvarh=round(kvarh_total_baru, 4),
        cos_phi=data.cos_phi,
        status=status_mesin,
        timestamp=datetime.now(),
    )
    db.add(db_log)
    db.commit()

    return {"status": status_mesin}


@app.get("/api/sensor/history")
def ambil_riwayat_data(db: Session = Depends(get_db), interval: str = Query("3s")):
    data = (
        db.query(models.SensorLog)
        .order_by(models.SensorLog.id.desc())
        .limit(10000)
        .all()
    )

    if not data:
        return {"pesan": "belum ada data"}

    data.reverse()
    data_terakhir_raw = data[-1]

    waktu_sekarang = data_terakhir_raw.timestamp
    jam_8_hari_ini = waktu_sekarang.replace(hour=8, minute=0, second=0, microsecond=0)

    if waktu_sekarang < jam_8_hari_ini:
        jam_8_hari_ini -= timedelta(days=1)

    data_awal_shift = (
        db.query(models.SensorLog)
        .filter(models.SensorLog.timestamp >= jam_8_hari_ini)
        .order_by(models.SensorLog.id.asc())
        .first()
    )

    baseline_shift = data_awal_shift.kwh if data_awal_shift else 0.0

    if interval == "3s":
        aggregated_data = data
    else:
        groups = collections.OrderedDict()
        for d in data:
            ts = d.timestamp
            if interval == "1m":
                k = ts.replace(second=0, microsecond=0)
            elif interval == "30m":
                minute_floor = 0 if ts.minute < 30 else 30
                k = ts.replace(minute=minute_floor, second=0, microsecond=0)
            elif interval == "1h":
                k = ts.replace(minute=0, second=0, microsecond=0)
            else:
                k = ts

            if k not in groups:
                groups[k] = []
            groups[k].append(d)

        aggregated_data = []
        for k, grp in groups.items():
            agg_i_r = sum(x.i_r for x in grp) / len(grp)
            agg_i_s = sum(x.i_s for x in grp) / len(grp)
            agg_i_t = sum(x.i_t for x in grp) / len(grp)
            agg_v = sum(x.v_l2l for x in grp) / len(grp)
            agg_pf = sum(x.cos_phi for x in grp) / len(grp)
            agg_kwh = grp[-1].kwh
            agg_status = grp[-1].status
            aggregated_data.append(
                AggregatedLog(
                    k, agg_i_r, agg_i_s, agg_i_t, agg_v, agg_pf, agg_kwh, agg_status
                )
            )

    # --- KAPASITAS DIMAKSIMALKAN UNTUK 1 SHIFT PENUH (10.000 TITIK) ---
    aggregated_data = aggregated_data[-10000:]

    akumulasi_shift_history = []
    pemakaian_1_jam_history = []
    hour_baselines = {}

    for d in aggregated_data:
        val_shift = d.kwh - baseline_shift
        akumulasi_shift_history.append(round(max(0.0, val_shift), 4))

        jam_data = d.timestamp.replace(minute=0, second=0, microsecond=0)
        if jam_data not in hour_baselines:
            awal_jam_db = (
                db.query(models.SensorLog)
                .filter(models.SensorLog.timestamp >= jam_data)
                .order_by(models.SensorLog.id.asc())
                .first()
            )
            hour_baselines[jam_data] = awal_jam_db.kwh if awal_jam_db else d.kwh

        val_jam = d.kwh - hour_baselines[jam_data]
        pemakaian_1_jam_history.append(round(max(0.0, val_jam), 4))

    return {
        "waktu": [d.timestamp.strftime("%H:%M:%S") for d in aggregated_data],
        "i_r_history": [round(d.i_r, 1) for d in aggregated_data],
        "i_s_history": [round(d.i_s, 1) for d in aggregated_data],
        "i_t_history": [round(d.i_t, 1) for d in aggregated_data],
        "v_l2l_history": [round(d.v_l2l, 1) for d in aggregated_data],
        "cos_phi_history": [round(d.cos_phi, 2) for d in aggregated_data],
        "akumulasi_shift_history": akumulasi_shift_history,
        "pemakaian_1_jam_history": pemakaian_1_jam_history,
        "status_history": [d.status for d in aggregated_data],
        "i_r": data_terakhir_raw.i_r,
        "i_s": data_terakhir_raw.i_s,
        "i_t": data_terakhir_raw.i_t,
        "cos_phi": data_terakhir_raw.cos_phi,
        "v_l2l": data_terakhir_raw.v_l2l,
        "status_terakhir": data_terakhir_raw.status,
        "kwh_akumulasi_sekarang": round(
            max(0.0, data_terakhir_raw.kwh - baseline_shift), 4
        ),
        "kwh_per_jam_sekarang": round(
            max(
                0.0,
                data_terakhir_raw.kwh
                - hour_baselines.get(
                    waktu_sekarang.replace(minute=0, second=0, microsecond=0),
                    data_terakhir_raw.kwh,
                ),
            ),
            4,
        ),
    }


@app.get("/", response_class=HTMLResponse)
def tampilkan_dashboard():
    with open("index.html", "r") as file:
        return file.read()


@app.get("/api/sensor/export")
def unduh_laporan_csv(db: Session = Depends(get_db)):
    semua_data = db.query(models.SensorLog).all()
    nama_file = "laporan_mesin.csv"
    with open(nama_file, mode="w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "ID",
                "Waktu",
                "Tegangan (V)",
                "Arus R (A)",
                "Arus S (A)",
                "Arus T (A)",
                "Energi (kWh)",
                "Reaktif (kVArh)",
                "Cos Phi",
                "Status",
            ]
        )
        for d in semua_data:
            waktu = (
                d.timestamp.strftime("%Y-%m-%d %H:%M:%S")
                if d.timestamp
                else "Tidak ada data"
            )
            writer.writerow(
                [
                    d.id,
                    waktu,
                    d.v_l2l,
                    d.i_r,
                    d.i_s,
                    d.i_t,
                    d.kwh,
                    d.kvarh,
                    d.cos_phi,
                    d.status,
                ]
            )
    return FileResponse(
        nama_file, media_type="text/csv", filename="Laporan_Riwayat_Mesin.csv"
    )
