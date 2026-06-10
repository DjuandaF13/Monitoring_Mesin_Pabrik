import random
from datetime import datetime, timedelta
from database import SessionLocal
import models

db = SessionLocal()
# Hapus data lama agar pengujian bersih
db.query(models.SensorLog).delete()
db.commit()

print("Membuat Data Uji Mesin Shredder (2 Jam Terakhir)...")

# LOGIKA WAKTU: Waktu selesai adalah saat ini (sekarang)
# Waktu mulai ditarik mundur 2 jam ke belakang
waktu_selesai = datetime.now()
waktu_sekarang = waktu_selesai - timedelta(hours=2)

kwh_total = 0.0
kvarh_total = 0.0
total_baris = 0

# Looping per 1 menit
while waktu_sekarang <= waktu_selesai:
    # Simulasi Tegangan
    v_l2l = round(random.uniform(378.0, 382.0), 1)

    # Simulasi Beban Mesin (Ampere)
    probabilitas = random.random()
    if probabilitas < 0.30:
        base_ampere = random.uniform(80.0, 110.0)  # Idle
    elif probabilitas < 0.90:
        base_ampere = random.uniform(200.0, 350.0)  # Normal
    else:
        base_ampere = random.uniform(420.0, 460.0)  # Overload (Spike)

    i_r = round(base_ampere, 1)
    i_s = round(base_ampere + random.uniform(-0.4, 0.4), 1)
    i_t = round(base_ampere + random.uniform(-0.4, 0.4), 1)
    cos_phi = round(random.uniform(0.85, 0.95), 2)

    # Indikator Status
    max_ampere = max(i_r, i_s, i_t)
    if max_ampere < 200.0:
        status_mesin = "Hijau"
    elif 200.0 <= max_ampere < 420.0:
        status_mesin = "Kuning"
    else:
        status_mesin = "Merah"

    # Perhitungan Energi per Menit
    kw = (1.732 * v_l2l * max_ampere * cos_phi) / 1000
    kwh_per_menit = kw / 60

    kwh_total += kwh_per_menit
    kvarh_total += kwh_per_menit * 0.2

    # Simpan ke Database
    db_log = models.SensorLog(
        v_l2l=v_l2l,
        i_r=i_r,
        i_s=i_s,
        i_t=i_t,
        kwh=round(kwh_total, 4),
        kvarh=round(kvarh_total, 4),
        cos_phi=cos_phi,
        status=status_mesin,
        timestamp=waktu_sekarang,  # Disimpan menggunakan waktu buatan
    )
    db.add(db_log)

    # Maju 1 menit
    waktu_sekarang += timedelta(minutes=1)
    total_baris += 1

db.commit()
db.close()
print(f"SUKSES! {total_baris} baris data (Rekaman 2 Jam terakhir) berhasil dimasukkan.")
