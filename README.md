# Pertemuan 10 – Kontrol Jarak Jauh (Node-RED + MQTT) di CachyOS

Arsitektur: **Python/ESP32  ⇄  Mosquitto (broker)  ⇄  Node-RED Dashboard**

| Fungsi | Topik | Arah |
|---|---|---|
| Suhu | `iot/kelas/sensor/suhu` | Device → Node-RED |
| LED | `iot/kelas/aktuator/led` | Node-RED → Device |
| Relay | `iot/kelas/aktuator/relay` | Node-RED → Device |
| PWM 0–255 | `iot/kelas/aktuator/pwm` | Node-RED → Device |
| Reset | `iot/kelas/aktuator/reset` (payload `RESET`) | Node-RED → Device |
| Status (feedback) | `iot/kelas/status/{led,relay,pwm}` | Device → Node-RED |

Isi paket:
```
iot_device.py            Pengganti ESP32 (Python)
flow-pertemuan10.json    Flow Node-RED (gauge, chart, switch, slider, button)
esp32_kontrol/*.ino      Kode ESP32 untuk TUGAS (DHT22, relay GPIO26, PWM GPIO2)
install_cachyos.sh       Instal semua kebutuhan
set_nim.sh               Ganti topik iot/kelas -> iot/<NIM>
```

---
## Langkah 0 – Ekstrak & instal
```bash
unzip pertemuan10.zip && cd pertemuan10
bash install_cachyos.sh
```
Skrip ini: install `mosquitto nodejs npm python`, menambah `listener 1883` + `allow_anonymous true`
(Mosquitto 2.x tanpa ini hanya menerima koneksi tanpa-auth dari localhost / ditolak), mengaktifkan
service, memasang Node-RED di `~/.npm-global`, dan membuat `venv` + `paho-mqtt`.

CachyOS memakai **fish** secara default, jadi tambahkan PATH:
```fish
fish_add_path ~/.npm-global/bin
```
(bash/zsh: `echo 'export PATH=$HOME/.npm-global/bin:$PATH' >> ~/.bashrc && source ~/.bashrc`)

## Langkah 1 – Verifikasi Mosquitto (Lapisan 1)
```bash
systemctl status mosquitto           # harus active (running)
ss -tlnp | grep 1883                 # port 1883 listen
```
Terminal A: `mosquitto_sub -h localhost -t "iot/kelas/#" -v`
Terminal B: `mosquitto_pub -h localhost -t "iot/kelas/sensor/suhu" -m "26.5"`
➜ Terminal A harus menampilkan `iot/kelas/sensor/suhu 26.5`. *(Screenshot untuk laporan)*

> Pada CachyOS perintah `mosquitto_sub/pub` langsung ada di PATH – tidak perlu `cd` ke folder instalasi seperti di Windows.

## Langkah 2 – Jalankan skrip Python (Lapisan 2)
```bash
source venv/bin/activate.fish        # bash/zsh: source venv/bin/activate
python iot_device.py
```
Terminal A (masih subscribe) harus menampilkan suhu tiap 3 detik. Uji kontrol manual dari Terminal C:
```bash
mosquitto_pub -h localhost -t "iot/kelas/aktuator/led" -m "ON"
mosquitto_pub -h localhost -t "iot/kelas/aktuator/pwm" -m "128"
mosquitto_pub -h localhost -t "iot/kelas/aktuator/led" -m "BLAH"   # harus "Perintah tidak dikenal"
```
Python menampilkan `[AKTUATOR] ...` dan Terminal A menampilkan `iot/kelas/status/led ON`.

## Langkah 3 – Node-RED + Dashboard (Lapisan 3)
```bash
node-red                  # biarkan jalan di terminal sendiri
```
Buka http://localhost:1880 lalu:
1. Menu (☰) → **Manage palette → Install** → cari `node-red-dashboard` → Install.
   (Alternatif CLI: hentikan Node-RED, `cd ~/.node-red && npm install node-red-dashboard`, jalankan lagi.)
2. Menu → **Import → select a file to import** → pilih `flow-pertemuan10.json` → Import.
3. Klik **Deploy**. Status node `mqtt in/out` harus hijau "connected".
4. Buka dashboard: http://localhost:1880/ui

Pengujian:
- Gauge & chart suhu bergerak tiap 3 detik.
- Klik switch **LED**/**Relay** → terminal Python menampilkan `LED/RELAY MENYALA`, teks Status berubah ON.
- Geser slider **PWM**, lepas → Python menampilkan nilai PWM.
- Tombol **Reset Semua** → semua kembali OFF/0.
- Uji sinkronisasi dari luar: `mosquitto_pub -h localhost -t "iot/kelas/aktuator/relay" -m "OFF"` → Status Relay di dashboard ikut OFF.

Uji ketahanan: `sudo systemctl restart mosquitto` → Python menampilkan "Terputus" lalu reconnect sendiri dan status dikirim ulang.

## Langkah 4 – Tugas kelompok (topik memakai NIM)
```bash
bash set_nim.sh 2211010123           # ganti dengan NIM Anda
```
Skrip mengganti `iot/kelas` → `iot/<NIM>` di flow, `.ino`, dan `iot_device.py`.
Lalu: hapus flow lama di Node-RED, import ulang `flow-pertemuan10.json`, Deploy, restart `python iot_device.py`.
(Tugas menyebut topik relay `iot/[NIM]/aktuator/relay` dan PWM `iot/[NIM]/aktuator/pwm` – sudah sesuai.)

### Kode ESP32 (syarat tugas: DHT22 tiap 3 dtk, relay GPIO26, PWM GPIO2)
Pilihan A – **Wokwi (tanpa hardware, paling mudah)**
1. Buka https://wokwi.com → New Project → ESP32.
2. Tempel isi `esp32_kontrol/esp32_kontrol.ino` ke `sketch.ino`.
3. Library Manager: tambah `PubSubClient`, `DHT sensor library`, `Adafruit Unified Sensor`.
4. Rangkai: DHT22 SDA → GPIO4 (VCC 3V3, GND); LED + resistor 220Ω → GPIO26; LED kedua + 220Ω → GPIO2.
5. Wokwi berjalan di cloud, **tidak bisa** menjangkau `localhost` Anda. Gunakan broker publik:
   - di `.ino`: `MQTT_HOST = "broker.emqx.io"` (sudah default), `BASE` berisi NIM unik;
   - di Node-RED: edit node broker "Mosquitto Lokal" → Server `broker.emqx.io`, port 1883 → Deploy.
   - Python tidak perlu dijalankan jika Wokwi dipakai.

Pilihan B – **ESP32 asli + Mosquitto lokal**
```bash
yay -S arduino-ide-bin      # atau: sudo pacman -S arduino-cli
sudo usermod -aG uucp $USER # akses port serial /dev/ttyUSB0 (logout/login ulang)
ip -4 addr | grep inet      # catat IP LAN laptop
```
Di `.ino`: isi `WIFI_SSID`, `WIFI_PASS`, `MQTT_HOST = "<IP LAN laptop>"`. Boards Manager: install `esp32` by Espressif.
Jika firewall aktif: `sudo ufw allow 1883/tcp` (atau `sudo firewall-cmd --add-port=1883/tcp`).
Laptop dan ESP32 harus satu jaringan Wi-Fi.

## Langkah 5 – Kumpulkan tugas
1. **Ekspor flow**: Node-RED → ☰ → Export → *all flows* → JSON → Download (atau kumpulkan `flow-pertemuan10.json`).
2. **File .ino**: `esp32_kontrol/esp32_kontrol.ino`
3. **Screenshot** dashboard (gauge suhu + switch): `spectacle` (KDE) → Rectangular Region.
4. **Video ≤ 60 detik** dashboard → perangkat: `sudo pacman -S obs-studio` (Screen Capture/PipeWire), tampilkan dashboard dan serial monitor/terminal Python berdampingan, klik switch & geser slider.

## Troubleshooting CachyOS
| Gejala | Solusi |
|---|---|
| `Connection refused` | `sudo systemctl status mosquitto`; cek `listener 1883` di `/etc/mosquitto/mosquitto.conf`; `journalctl -u mosquitto -e` |
| `node-red: command not found` | PATH belum ditambah (lihat Langkah 0) |
| `error: externally-managed-environment` saat pip | Wajib pakai `venv` (sudah dipakai di skrip) |
| Node dashboard tidak muncul di palette | Install `node-red-dashboard`, lalu restart Node-RED |
| Gauge diam | Topik `mqtt in` harus sama persis dengan yang dipublish |
| Switch tidak berpengaruh | Pastikan On/Off value `ON`/`OFF` dan node `mqtt out` terhubung broker (hijau) |
| `/dev/ttyUSB0` permission denied | `sudo usermod -aG uucp $USER` lalu login ulang |
| Port 1880 dipakai | `ss -tlnp | grep 1880` lalu hentikan prosesnya |

Jalankan otomatis (opsional): `sudo systemctl enable --now mosquitto` (sudah dilakukan skrip).

Catatan perbaikan dari modul: callback paho-mqtt dibuat versi 2.x (modul memakai API 1 yang deprecated),
flow memakai `offvalue` (bukan `ovalue`), broker `127.0.0.1` agar tidak terkena resolusi IPv6 `localhost`,
dan status dikirim dengan `retain` sehingga dashboard langsung sinkron saat dibuka ulang.
