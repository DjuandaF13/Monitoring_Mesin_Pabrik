import random
from datetime import datetime, timedelta
from database import SessionLocal
import models

# Buka jalur langsung ke Database
db = SessionLocal()

# 1. Hapus riwayat lama agar laporan dari jam 8 pagi bersih
db.query(models.SensorLog).delete()
db.commit()

print("Memulai pembuatan data simulasi Mesin Shredder PER JAM (08:00 - 16:00)...")

# 2. Atur waktu mulai (Hari ini, jam 08:00 pagi)
waktu_sekarang = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
waktu_selesai = waktu_sekarang.replace(hour=16, minute=0, second=0)

# Meteran awal
kwh_total = 1500.0
kvarh_total = 200.0
total_baris = 0

# 3. Looping: Maju 1 JAM setiap putaran
while waktu_sekarang <= waktu_selesai:
    # KONDISI 1: JAM ISTIRAHAT (Hanya tepat di jam 12:00)
    if waktu_sekarang.hour == 12:
        i_r = i_s = i_t = 0.0
        v_l2l = 0.0
        cos_phi = 0.0
        status_mesin = "MATI (ISTIRAHAT)"
        # Note: kwh_total tidak bertambah karena mesin mati

    # KONDISI 2: MESIN SHREDDER MENYALA
    else:
        v_l2l = round(random.uniform(378.0, 382.0), 1)

        # Karakteristik Shredder:
        # 60% Menggiling Normal, 30% Idle (kosong), 10% Overload (karet nyangkut)
        probabilitas = random.random()

        if probabilitas < 0.30:
            # Idle (Mesin muter tapi gak ada karet)
            base_ampere = random.uniform(80.0, 110.0)
        elif probabilitas < 0.90:
            # Menggiling Karet Normal
            base_ampere = random.uniform(200.0, 350.0)
        else:
            # Karet Keras / Overload! (Spike)
            base_ampere = random.uniform(420.0, 460.0)

        # Toleransi gap maksimal 0.9A antar phasa
        i_r = round(base_ampere, 1)
        i_s = round(base_ampere + random.uniform(-0.4, 0.4), 1)
        i_t = round(base_ampere + random.uniform(-0.4, 0.4), 1)

        cos_phi = round(random.uniform(0.85, 0.95), 2)

        # Penentuan Status
        max_ampere = max(i_r, i_s, i_t)
        if max_ampere < 200.0:
            status_mesin = "Hijau"
        elif 200.0 <= max_ampere < 420.0:
            status_mesin = "Kuning"
        else:
            status_mesin = "Merah"

        # PERHITUNGAN KWH REALISTIS PER JAM
        # Rumus Daya 3-Phasa: P (kW) = (1.732 * V * I * PF) / 1000
        kw = (1.732 * v_l2l * max_ampere * cos_phi) / 1000
        kwh_per_jam = kw * 1  # Dikali 1 karena data ini mewakili pemakaian 1 jam penuh

        kwh_total += kwh_per_jam
        kvarh_total += kwh_per_jam * 0.2

    # 4. Simpan ke Database dengan WAKTU CUSTOM
    db_log = models.SensorLog(
        v_l2l=v_l2l,
        i_r=i_r,
        i_s=i_s,
        i_t=i_t,
        kwh=round(kwh_total, 2),
        kvarh=round(kvarh_total, 2),
        cos_phi=cos_phi,
        status=status_mesin,
        timestamp=waktu_sekarang,
    )
    db.add(db_log)

    # Tambah waktu 1 JAM untuk data berikutnya
    waktu_sekarang += timedelta(hours=1)
    total_baris += 1

db.commit()
db.close()

print(
    f"SUKSES! {total_baris} baris data (Dari 08:00 s.d 16:00, Interval: 1 Jam) berhasil dibuat dan dimasukkan ke database."
)
