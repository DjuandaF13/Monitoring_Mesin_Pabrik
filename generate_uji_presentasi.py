import random
from datetime import datetime, timedelta
from database import SessionLocal
import models

db = SessionLocal()
db.query(models.SensorLog).delete()
db.commit()

print("Membuat Data Uji Presentasi (08:00 - 16:00)...")
print(
    "Skenario: Operator Responsif (Beban dominan <200A, Overload ditangani dengan cepat)"
)

waktu_sekarang = datetime.now().replace(hour=8, minute=0, second=0, microsecond=0)
waktu_selesai = waktu_sekarang.replace(hour=16, minute=0, second=0)

kwh_total = 0.0
kvarh_total = 0.0
total_baris = 0

durasi_state_tersisa = 0
state_sekarang = "OPTIMAL"
base_ampere = 150.0

while waktu_sekarang <= waktu_selesai:
    # =============================================================
    # JAM ISTIRAHAT (12:00 - 13:00) MESIN MATI
    # =============================================================
    if 12 <= waktu_sekarang.hour < 13:
        i_r = i_s = i_t = 0.0
        v_l2l = 0.0
        cos_phi = 0.0
        status_mesin = "Mati (Istirahat)"

        base_ampere = 0.0
        durasi_state_tersisa = 0
        kwh_bertambah = 0.0

    else:
        # =============================================================
        # MESIN MENYALA (Skenario Operator Pintar & Responsif)
        # =============================================================
        if durasi_state_tersisa <= 0:
            probabilitas = random.random()

            # 15% Waktu Mesin Muter Kosong
            if probabilitas < 0.15:
                state_sekarang = "IDLE"
                durasi_state_tersisa = random.randint(5, 10)  # 15 - 30 detik

            # 70% Waktu Operator menjaga di zona sangat ideal dan aman (<200A)
            elif probabilitas < 0.85:
                state_sekarang = "OPTIMAL"
                durasi_state_tersisa = random.randint(
                    20, 50
                )  # Tahan lama (1 - 2.5 Menit)

            # 10% Terjadi lonjakan kuning, OPERATOR LANGSUNG SADAR DARI DASHBOARD
            elif probabilitas < 0.95:
                state_sekarang = "WARNING"
                durasi_state_tersisa = random.randint(
                    3, 5
                )  # Hanya dibiarkan 9 - 15 detik!

            # 5% Nyangkut keras (Merah), OPERATOR PANIK & LANGSUNG KURANGI BEBAN
            else:
                state_sekarang = "CRITICAL"
                durasi_state_tersisa = random.randint(
                    2, 3
                )  # Hanya dibiarkan 6 - 9 detik!

        durasi_state_tersisa -= 1

        # Tentukan target Ampere sesuai State
        if state_sekarang == "IDLE":
            target_min, target_max = 80.0, 110.0
        elif state_sekarang == "OPTIMAL":
            target_min, target_max = (
                160.0,
                195.0,
            )  # Aman persis di bawah garis hijau 200A
        elif state_sekarang == "WARNING":
            target_min, target_max = 220.0, 310.0  # Masuk zona kuning
        else:
            target_min, target_max = 420.0, 460.0  # Masuk zona merah

        # Logika Smoothing (Inersia Karet & Putaran Mesin)
        if base_ampere < target_min:
            # Lonjakan cukup cepat saat karet masuk
            base_ampere += random.uniform(15.0, 35.0)
            if base_ampere > target_max:
                base_ampere = target_max
        elif base_ampere > target_max:
            # Operator menurunkan beban dengan agresif saat tau overload
            base_ampere -= random.uniform(25.0, 45.0)
            if base_ampere < target_min:
                base_ampere = target_min
        else:
            # Getaran wajar saat menggiling konstan
            base_ampere += random.uniform(-4.0, 4.0)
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
print(f"SUKSES! {total_baris} baris data skenario responsif berhasil disuntikkan!")
