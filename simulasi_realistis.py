import random
from datetime import datetime, timedelta
from database import SessionLocal
import models

db = SessionLocal()
db.query(models.SensorLog).delete()
db.commit()

print("Membuat Data Uji Realistis Shredder 1 Shift (08:00 - 16:00)...")
print("Mohon tunggu beberapa detik, proses ini akan menyuntikkan 9.600 baris data...")

waktu_sekarang = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
waktu_selesai = waktu_sekarang.replace(hour=16, minute=0, second=0)

kwh_total = 0.0
kvarh_total = 0.0
total_baris = 0

durasi_state_tersisa = 0
state_sekarang = "NORMAL"
base_ampere = 250.0

while waktu_sekarang <= waktu_selesai:
    # =============================================================
    # LOGIKA REALISTIS PABRIK: JAM ISTIRAHAT (12:00 - 13:00)
    # =============================================================
    if 12 <= waktu_sekarang.hour < 13:
        i_r = i_s = i_t = 0.0
        v_l2l = 0.0  # Tegangan dimatikan/panel off
        cos_phi = 0.0
        status_mesin = "Mati (Istirahat)"

        # Reset state machine agar ketika nyala jam 13:00 mulai dari awal
        base_ampere = 0.0
        durasi_state_tersisa = 0

        # Energi tidak bertambah saat istirahat
        kwh_bertambah = 0.0

    else:
        # =============================================================
        # MESIN MENYALA (State Machine Fluktuasi)
        # =============================================================
        if durasi_state_tersisa <= 0:
            probabilitas = random.random()
            if probabilitas < 0.15:
                state_sekarang = "IDLE"
                durasi_state_tersisa = random.randint(5, 10)
            elif probabilitas < 0.40:
                state_sekarang = "RINGAN"
                durasi_state_tersisa = random.randint(10, 20)
            elif probabilitas < 0.85:
                state_sekarang = "NORMAL"
                durasi_state_tersisa = random.randint(15, 30)
            else:
                state_sekarang = "OVERLOAD"
                durasi_state_tersisa = random.randint(5, 7)

        durasi_state_tersisa -= 1

        if state_sekarang == "IDLE":
            target_min, target_max = 80.0, 110.0
        elif state_sekarang == "RINGAN":
            target_min, target_max = 130.0, 190.0
        elif state_sekarang == "NORMAL":
            target_min, target_max = 220.0, 350.0
        else:
            target_min, target_max = 420.0, 450.0

        if base_ampere < target_min:
            base_ampere += random.uniform(15.0, 30.0)
            if base_ampere > target_max:
                base_ampere = target_max
        elif base_ampere > target_max:
            base_ampere -= random.uniform(15.0, 30.0)
            if base_ampere < target_min:
                base_ampere = target_min
        else:
            base_ampere += random.uniform(-5.0, 5.0)
            base_ampere = max(target_min, min(target_max, base_ampere))

        i_r = round(base_ampere, 1)
        i_s = round(base_ampere + random.uniform(-0.4, 0.4), 1)
        i_t = round(base_ampere + random.uniform(-0.4, 0.4), 1)

        v_l2l = round(random.uniform(378.0, 382.0), 1)
        cos_phi = round(random.uniform(0.85, 0.95), 2)

        max_ampere = max(i_r, i_s, i_t)
        if max_ampere < 200.0:
            status_mesin = "Hijau"
        elif 200.0 <= max_ampere < 420.0:
            status_mesin = "Kuning"
        else:
            status_mesin = "Merah"

        kw = (1.732 * v_l2l * max_ampere * cos_phi) / 1000
        kwh_bertambah = kw * (3.0 / 3600.0)

    # ------------------------------------------------------------------
    # TAMBAH AKUMULASI (Baik saat jalan maupun istirahat)
    # ------------------------------------------------------------------
    kwh_total += kwh_bertambah
    kvarh_total += kwh_bertambah * 0.2

    # SIMPAN KE DATABASE
    db_log = models.SensorLog(
        v_l2l=v_l2l,
        i_r=i_r,
        i_s=i_s,
        i_t=i_t,
        kwh=round(kwh_total, 4),
        kvarh=round(kvarh_total, 4),
        cos_phi=cos_phi,
        status=status_mesin,
        timestamp=waktu_sekarang,
    )
    db.add(db_log)

    waktu_sekarang += timedelta(seconds=3)
    total_baris += 1

db.commit()
db.close()
print(
    f"SUKSES! {total_baris} baris data (Satu Shift Penuh 08:00 - 16:00) berhasil dibuat."
)
