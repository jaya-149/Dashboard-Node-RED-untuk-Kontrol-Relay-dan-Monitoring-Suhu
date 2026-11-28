#!/usr/bin/env python3
"""
Simulasi perangkat IoT (pengganti ESP32) - Pertemuan 10.
- Publish suhu (simulasi / DHT22 asli) tiap INTERVAL detik
- Subscribe: led, relay, pwm, reset
- Feedback status tiap aktuator ke topik status/*
Kompatibel paho-mqtt 2.x (default di Arch/CachyOS).
"""
import os
import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
BASE = os.getenv("TOPIC_BASE", "iot/kelas")      # ganti ke iot/<NIM> untuk tugas
INTERVAL_PUBLISH = int(os.getenv("INTERVAL", "3"))  # detik (tugas: 3 detik)
CLIENT_ID = "PythonDevice-001"

TOPIC_SUHU = f"{BASE}/sensor/suhu"
TOPIC_LED = f"{BASE}/aktuator/led"
TOPIC_RELAY = f"{BASE}/aktuator/relay"
TOPIC_PWM = f"{BASE}/aktuator/pwm"
TOPIC_RESET = f"{BASE}/aktuator/reset"
TOPIC_STATUS_LED = f"{BASE}/status/led"
TOPIC_STATUS_RELAY = f"{BASE}/status/relay"
TOPIC_STATUS_PWM = f"{BASE}/status/pwm"

# ================= STATE =================
state = {"led": "OFF", "relay": "OFF", "pwm": 0}


def publish_status(client):
    client.publish(TOPIC_STATUS_LED, state["led"], qos=0, retain=True)
    client.publish(TOPIC_STATUS_RELAY, state["relay"], qos=0, retain=True)
    client.publish(TOPIC_STATUS_PWM, str(state["pwm"]), qos=0, retain=True)


def parse_onoff(payload):
    if payload in ("ON", "1"):
        return "ON"
    if payload in ("OFF", "0"):
        return "OFF"
    return None


# ================= CALLBACK MQTT (paho 2.x) =================
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("[MQTT] Terhubung ke broker")
        for t in (TOPIC_LED, TOPIC_RELAY, TOPIC_PWM, TOPIC_RESET):
            client.subscribe(t, qos=0)
            print(f"[MQTT] Subscribe: {t}")
        publish_status(client)  # sinkronisasi status saat (re)connect
    else:
        print(f"[MQTT] Gagal terhubung, kode: {reason_code}")


def on_message(client, userdata, msg):
    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic in (TOPIC_LED, TOPIC_RELAY):
        key = "led" if msg.topic == TOPIC_LED else "relay"
        val = parse_onoff(payload)
        if val is None:
            print(f"[AKTUATOR] Perintah tidak dikenal: {payload}")
            return
        state[key] = val
        print(f"[AKTUATOR] {key.upper()} {'MENYALA' if val == 'ON' else 'MATI'}")

    elif msg.topic == TOPIC_PWM:
        try:
            v = int(float(payload))
        except ValueError:
            print(f"[AKTUATOR] Nilai PWM tidak valid: {payload}")
            return
        state["pwm"] = max(0, min(255, v))
        bar = "#" * (state["pwm"] // 16)
        print(f"[AKTUATOR] PWM = {state['pwm']:3d} |{bar}")

    elif msg.topic == TOPIC_RESET:
        if payload.upper() == "RESET":
            state.update({"led": "OFF", "relay": "OFF", "pwm": 0})
            print("[AKTUATOR] RESET: semua aktuator dimatikan")
        else:
            return

    publish_status(client)
    print(f"[MQTT] Status: {state}")


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    print(f"[MQTT] Terputus (kode: {reason_code}). Mencoba reconnect...")


# ================= SENSOR =================
def baca_suhu():
    """Simulasi DHT22. Untuk Raspberry Pi + DHT22 asli ganti dengan library adafruit-circuitpython-dht."""
    return round(27.0 + random.uniform(-1.5, 1.5), 2)


def publish_loop(client):
    while True:
        try:
            suhu = baca_suhu()
            if suhu is not None:
                client.publish(TOPIC_SUHU, str(suhu), qos=0)
                print(f"[SENSOR] Publish suhu: {TOPIC_SUHU} -> {suhu} °C")
        except Exception as e:  # jangan biarkan thread mati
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
