#include <WiFi.h>
#include <HTTPClient.h>
#include <ModbusMaster.h>
#include <ArduinoJson.h>

// ==========================================
// 1. PENGATURAN JARINGAN
// ==========================================
const char* WIFI_SSID = "PT NUSIRA LANGKAT(GBJ)";
const char* WIFI_PASSWORD = "NSI_2122";

// Ganti 192.168.x.x dengan IP Address komputermu (IPv4)
const char* SERVER_URL = "http://192.168.1.88:8000/api/sensor"; 

// ==========================================
// 2. PENGATURAN PIN HARDWARE
// ==========================================
#define MAX485_DE_RE 4 
#define RX2_PIN 16
#define TX2_PIN 17

#define RELAY_HIJAU 12
#define RELAY_KUNING 13
#define RELAY_HITAM 14

// ==========================================
// 3. REGISTER MODBUS (DARI MANUAL CHINT DTSU666)
// ==========================================
const uint16_t REG_VOLT_L2L = 0x2000; // Uab (Tegangan Line-to-Line)
const uint16_t REG_AMP_R    = 0x200C; // Ia (Arus Fasa R)
const uint16_t REG_AMP_S    = 0x200E; // Ib (Arus Fasa S)
const uint16_t REG_AMP_T    = 0x2010; // Ic (Arus Fasa T)
const uint16_t REG_KWH      = 0x101E; // ImpEp (Total Active Energy)
const uint16_t REG_KVARH    = 0x1032; // Q1Eq (Reactive Energy)

ModbusMaster node;

void preTransmission() { digitalWrite(MAX485_DE_RE, 1); }
void postTransmission() { digitalWrite(MAX485_DE_RE, 0); }

void setup() {
  Serial.begin(115200);
  
  pinMode(RELAY_HIJAU, OUTPUT);
  pinMode(RELAY_KUNING, OUTPUT);
  pinMode(RELAY_HITAM, OUTPUT);
  
  pinMode(MAX485_DE_RE, OUTPUT);
  digitalWrite(MAX485_DE_RE, 0); 

  // Komunikasi Serial ke Modul RS485 (Baudrate Default Chint = 9600)
  Serial2.begin(9600, SERIAL_8N1, RX2_PIN, TX2_PIN);
  node.begin(1, Serial2); // Slave ID bawaan pabrik biasanya 1
  node.preTransmission(preTransmission);
  node.postTransmission(postTransmission);

  Serial.print("Menghubungkan ke Wi-Fi");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWi-Fi Terhubung!");
}

// Fungsi pembacaan sensor Float 32-bit (2 Register)
float bacaSensor(uint16_t alamat) {
  // Meteran Chint merespons dengan Holding Register (0x03)
  uint8_t hasil = node.readHoldingRegisters(alamat, 2);
  
  if (hasil == node.ku8MBSuccess) {
    // Menggabungkan 2 data 16-bit menjadi 1 data 32-bit
    uint32_t dataKasar = (node.getResponseBuffer(0) << 16) | node.getResponseBuffer(1);
    float nilaiAkhir;
    memcpy(&nilaiAkhir, &dataKasar, sizeof(nilaiAkhir));
    return nilaiAkhir;
  }
  
  // Menampilkan error di Serial Monitor jika kabel data terbalik/putus
  Serial.print("Gagal baca alamat 0x");
  Serial.print(alamat, HEX);
  Serial.print(" | Kode Error: ");
  Serial.println(hasil);
  
  return 0.0; 
}

void loop() {
  // 1. Ambil data dari sensor pabrik
  float voltL2L = bacaSensor(REG_VOLT_L2L);
  float ampR = bacaSensor(REG_AMP_R);
  float ampS = bacaSensor(REG_AMP_S);
  float ampT = bacaSensor(REG_AMP_T);
  float kwh = bacaSensor(REG_KWH);
  float kvarh = bacaSensor(REG_KVARH);

  // 2. Susun data menjadi format JSON
  StaticJsonDocument<256> doc;
  doc["v_l2l"] = voltL2L;
  doc["i_r"] = ampR;
  doc["i_s"] = ampS;
  doc["i_t"] = ampT;
  doc["kwh"] = kwh;
  doc["kvarh"] = kvarh;

  String dataKirim;
  serializeJson(doc, dataKirim);
  Serial.println("\nMengirim data: " + dataKirim);

  // 3. Kirim data ke Server FastAPI via Wi-Fi
  if (WiFi.status() == WL_CONNECTED) {
    HTTPClient http;
    http.begin(SERVER_URL);
    http.addHeader("Content-Type", "application/json");

    int kodeRespons = http.POST(dataKirim);

    // 4. Jika pengiriman berhasil, baca balasan server
    if (kodeRespons > 0) {
      String balasan = http.getString();
      Serial.println("Balasan Server: " + balasan);
      
      StaticJsonDocument<128> docBalasan;
      deserializeJson(docBalasan, balasan);
      const char* statusMesin = docBalasan["status"];

      digitalWrite(RELAY_HIJAU, LOW);
      digitalWrite(RELAY_KUNING, LOW);
      digitalWrite(RELAY_HITAM, LOW);

      if (strcmp(statusMesin, "Hijau") == 0) digitalWrite(RELAY_HIJAU, HIGH);
      else if (strcmp(statusMesin, "Kuning") == 0) digitalWrite(RELAY_KUNING, HIGH);
      else if (strcmp(statusMesin, "Hitam") == 0) digitalWrite(RELAY_HITAM, HIGH);

    } else {
      Serial.print("Gagal mengirim data ke Server. Kode HTTP: ");
      Serial.println(kodeRespons);
    }
    http.end();
  } else {
    Serial.println("Wi-Fi terputus!");
  }

  // Tunggu 3 detik sesuai spesifikasi arsitektur
  delay(3000); 
}