import requests
import time
import random

URL = "http://127.0.0.1:8000/api/sensor"

print("Memulai Simulasi AKTIF Real-Time ESP32 (Interval 3 Detik)...")
print(
    "Perhitungan kWh dimulai dari 0 dan dihitung otomatis oleh server secara presisi.\n"
)

# Kita set simulasi berjalan terus tanpa batas (bisa dihentikan dengan Ctrl+C)
putaran = 1
while True:
    # Karakteristik beban Shredder karet dinamis (Fluktuasi Arus besar)
    base_ampere = round(random.uniform(80.0, 440.0), 1)

    # Jarak toleransi antar fasa maksimal 0.9A
    i_r = base_ampere
    i_s = round(base_ampere + random.uniform(-0.4, 0.4), 1)
    i_t = round(base_ampere + random.uniform(-0.4, 0.4), 1)

    payload = {
        "v_l2l": round(random.uniform(378.0, 382.0), 1),
        "i_r": i_r,
        "i_s": i_s,
        "i_t": i_t,
        "kwh": 0.0,  # Mengirim nilai mentah 0 karena server yang akan menghitung akumulasinya
        "kvarh": 0.0,
        "cos_phi": round(random.uniform(0.85, 0.95), 2),
    }

    try:
        response = requests.post(URL, json=payload)
        max_ampere = max(i_r, i_s, i_t)
        status_server = response.json()["status"]

        print(
            f"[{putaran}] Terkirim -> Beban: {max_ampere}A | PF: {payload['cos_phi']} | Respons Server: {status_server}"
        )
        putaran += 1
    except Exception as e:
        print("Gagal terhubung. Pastikan server FastAPI (main.py) menyala!")

    # JEDA RENCANA AWAL: TEPAT 3 DETIK
    time.sleep(3)
