#!/usr/bin/env python3
"""
Proyek Mini - Dashboard Node-RED untuk Kontrol Relay dan Monitoring Suhu.
Python (pengganti ESP32):
- Mengirim suhu DHT22 (simulasi) tiap 3 detik  -> iot/<NIM>/sensor/suhu
- Menerima perintah relay "ON"/"OFF"           -> iot/<NIM>/aktuator/relay  (GPIO 26)
- Menerima nilai PWM 0-255                     -> iot/<NIM>/aktuator/pwm    (GPIO 2, LED)
Kompatibel paho-mqtt 2.x.
Ganti NIM: bash set_nim.sh <NIM>  (atau env TOPIC_BASE=iot/<NIM>)
"""
import os
import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
BASE = os.getenv("TOPIC_BASE", "iot/2410020149")           # ganti NIM dengan NIM Anda
INTERVAL_PUBLISH = 3                                  # detik (sesuai tugas)
CLIENT_ID = "PythonDevice-001"

RELAY_GPIO = 26
PWM_GPIO = 2

TOPIC_SUHU = f"{BASE}/sensor/suhu"
TOPIC_RELAY = f"{BASE}/aktuator/relay"
TOPIC_PWM = f"{BASE}/aktuator/pwm"
TOPIC_STATUS_RELAY = f"{BASE}/status/relay"
TOPIC_STATUS_PWM = f"{BASE}/status/pwm"

# ================= STATE =================
state = {"relay": "OFF", "pwm": 0}


def publish_status(client):
    client.publish(TOPIC_STATUS_RELAY, state["relay"], qos=0, retain=True)
    client.publish(TOPIC_STATUS_PWM, str(state["pwm"]), qos=0, retain=True)


# ================= CALLBACK MQTT (paho 2.x) =================
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("[MQTT] Terhubung ke broker")
        for t in (TOPIC_RELAY, TOPIC_PWM):
            client.subscribe(t, qos=0)
            print(f"[MQTT] Subscribe: {t}")
        publish_status(client)
    else:
        print(f"[MQTT] Gagal terhubung, kode: {reason_code}")


def on_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic == TOPIC_RELAY:
        cmd = payload.upper()
        if cmd == "ON":
            state["relay"] = "ON"
        elif cmd == "OFF":
            state["relay"] = "OFF"
        else:
            print(f"[AKTUATOR] Perintah relay tidak dikenal: {payload}")
            return
        print(f"[GPIO {RELAY_GPIO}] Relay {'MENYALA' if state['relay'] == 'ON' else 'MATI'}")

    elif msg.topic == TOPIC_PWM:
        try:
            v = int(float(payload))
        except ValueError:
            print(f"[AKTUATOR] Nilai PWM tidak valid: {payload}")
            return
        state["pwm"] = max(0, min(255, v))
        bar = "#" * (state["pwm"] // 16)
        print(f"[GPIO {PWM_GPIO}] PWM LED = {state['pwm']:3d} |{bar}")

    publish_status(client)


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    print(f"[MQTT] Terputus (kode: {reason_code}). Mencoba reconnect...")


# ================= SENSOR =================
def baca_suhu():
    """Simulasi DHT22. Untuk Raspberry Pi + DHT22 asli gunakan adafruit-circuitpython-dht."""
    return round(27.0 + random.uniform(-1.5, 1.5), 1)


def publish_loop(client):
    while True:
        try:
            suhu = baca_suhu()
            client.publish(TOPIC_SUHU, str(suhu), qos=0)
            print(f"[SENSOR] {TOPIC_SUHU} -> {suhu} °C")
        except Exception as e:
            print(f"[SENSOR] Error: {e}")
        time.sleep(INTERVAL_PUBLISH)


# ================= MAIN =================
def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=CLIENT_ID, protocol=mqtt.MQTTv311)
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT} (base topik: {BASE})")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()
    time.sleep(1)

    threading.Thread(target=publish_loop, args=(client,), daemon=True).start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
