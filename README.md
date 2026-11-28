# Proyek Mini – Dashboard Node-RED untuk Kontrol Relay dan Monitoring Suhu

Arsitektur: **ESP32 / Python ⇄ Mosquitto (broker) ⇄ Node-RED Dashboard**

| Fungsi | Topik | Arah |
|---|---|---|
| Suhu DHT22 (tiap 3 detik) | `iot/2410020149/sensor/suhu` | Device → Node-RED |
| Relay `"ON"`/`"OFF"` (GPIO 26) | `iot/2410020149/aktuator/relay` | Node-RED → Device |
| PWM 0–255 (LED GPIO 2) | `iot/2410020149/aktuator/pwm` | Node-RED → Device |
| Feedback status | `iot/2410020149/status/relay`, `iot/[NIM]/status/pwm` | Device → Node-RED |

## Isi
```
flow-pertemuan10.json        Flow Node-RED: mqtt in, ui_gauge, ui_switch, ui_slider
esp32_kontrol/*.ino          Kode ESP32 (DHT22 GPIO4, relay GPIO26, PWM LED GPIO2)
iot_device.py                Alternatif Python (simulasi perangkat)
set_nim.sh                   Ganti placeholder NIM -> NIM Anda
install_cachyos.sh           Instal kebutuhan di CachyOS
```

## Langkah
1. Ganti NIM (wajib, sekali saja):
   ```bash
   bash set_nim.sh 2410020149      # sudah dijalankan untuk NIM 2410020149
   ```
2. Instal & jalankan broker: `bash install_cachyos.sh` (Mosquitto, Node-RED, venv + paho-mqtt).
3. Node-RED: `node-red` → http://localhost:1880 → install palette `node-red-dashboard` →
   Import `flow-pertemuan10.json` → **Deploy** → buka http://localhost:1880/ui
4. Perangkat (pilih salah satu):
   - **Python**: `source venv/bin/activate && python iot_device.py`
   - **ESP32/Wokwi**: tempel `esp32_kontrol.ino`. Wokwi tidak bisa akses `localhost`, jadi pakai broker publik
     `broker.emqx.io` (default di .ino) dan ubah server broker di Node-RED ke `broker.emqx.io`.
     Rangkaian: DHT22 → GPIO4, LED/relay → GPIO26, LED (PWM) + resistor 220Ω → GPIO2.
     Library: `PubSubClient`, `DHT sensor library`, `Adafruit Unified Sensor`.

## Pengujian
- Gauge suhu bergerak tiap 3 detik.
- Switch **Relay** → serial/terminal menampilkan relay ON/OFF (GPIO 26).
- Slider **PWM** (0–255, lepas slider untuk kirim) → kecerahan LED GPIO 2 berubah.
- Manual: `mosquitto_pub -h localhost -t "iot/<NIM>/aktuator/relay" -m "ON"`

## Pengumpulan
1. `flow-pertemuan10.json`  2. `esp32_kontrol.ino` / `iot_device.py`
3. Screenshot dashboard (gauge + switch)  4. Video ≤ 60 detik  5. Upload ke GitHub, kirim link ke Classroom.
