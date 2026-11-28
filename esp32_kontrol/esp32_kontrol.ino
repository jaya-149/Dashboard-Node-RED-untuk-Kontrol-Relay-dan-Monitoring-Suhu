/*
 * Pertemuan 10 - Kontrol Jarak Jauh (ESP32 + DHT22 + MQTT)
 * Pin: DHT22 -> GPIO4 | Relay/LED -> GPIO26 | LED PWM -> GPIO2
 * Library: PubSubClient, "DHT sensor library" (Adafruit), Adafruit Unified Sensor
 * Berfungsi di board ESP32 core 2.x maupun 3.x.
 */
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

// ===== KONFIGURASI =====
const char* WIFI_SSID = "Wokwi-GUEST";   // ganti SSID Wi-Fi jika pakai board asli
const char* WIFI_PASS = "";
const char* MQTT_HOST = "broker.emqx.io"; // Wokwi: broker publik. Board asli + Mosquitto lokal: IP LAN laptop
const int   MQTT_PORT = 1883;
const char* BASE      = "iot/kelas";      // ganti: "iot/<NIM>"

#define DHT_PIN    4
#define DHT_TYPE   DHT22
#define RELAY_PIN  26
#define PWM_PIN    2
#define PWM_FREQ   5000
#define PWM_BITS   8
#define PWM_CH     0                      // dipakai core 2.x saja
const unsigned long INTERVAL_MS = 3000;

DHT dht(DHT_PIN, DHT_TYPE);
WiFiClient espClient;
PubSubClient mqtt(espClient);

String T_SUHU, T_RELAY, T_PWM, T_LED, T_RESET, S_RELAY, S_PWM;
String relayState = "OFF";
int pwmValue = 0;
unsigned long lastPub = 0;

void pwmInit() {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PWM_PIN, PWM_FREQ, PWM_BITS);
#else
  ledcSetup(PWM_CH, PWM_FREQ, PWM_BITS);
  ledcAttachPin(PWM_PIN, PWM_CH);
#endif
}

void pwmWrite(int v) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PWM_PIN, v);
#else
  ledcWrite(PWM_CH, v);
#endif
}

void publishStatus() {
  mqtt.publish(S_RELAY.c_str(), relayState.c_str(), true);
  mqtt.publish(S_PWM.c_str(), String(pwmValue).c_str(), true);
}

void setRelay(bool on) {
  digitalWrite(RELAY_PIN, on ? HIGH : LOW);
  relayState = on ? "ON" : "OFF";
}

void callback(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  msg.trim();
  String t = String(topic);
  Serial.printf("[MQTT] %s -> %s\n", topic, msg.c_str());

  if (t == T_RELAY || t == T_LED) {
    if (msg == "ON" || msg == "1") setRelay(true);
    else if (msg == "OFF" || msg == "0") setRelay(false);
    else { Serial.println("Perintah tidak dikenal"); return; }
  } else if (t == T_PWM) {
    pwmValue = constrain(msg.toInt(), 0, 255);
    pwmWrite(pwmValue);
  } else if (t == T_RESET) {
    if (msg != "RESET") return;
    setRelay(false);
    pwmValue = 0;
    pwmWrite(0);
  }
  publishStatus();
}

void connectWiFi() {
  Serial.print("Wi-Fi");
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println(" terhubung: " + WiFi.localIP().toString());
}

void connectMQTT() {
  while (!mqtt.connected()) {
    if (WiFi.status() != WL_CONNECTED) connectWiFi();
    String cid = "esp32-" + String((uint32_t)ESP.getEfuseMac(), HEX);
    Serial.print("MQTT...");
    if (mqtt.connect(cid.c_str())) {
      Serial.println(" terhubung");
      mqtt.subscribe(T_RELAY.c_str());
      mqtt.subscribe(T_LED.c_str());
      mqtt.subscribe(T_PWM.c_str());
      mqtt.subscribe(T_RESET.c_str());
      publishStatus();
    } else {
      Serial.printf(" gagal rc=%d, ulang 3 detik\n", mqtt.state());
      delay(3000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(RELAY_PIN, OUTPUT);
  setRelay(false);
  pwmInit();
  pwmWrite(0);
  dht.begin();

  String b = String(BASE);
  T_SUHU = b + "/sensor/suhu";
  T_RELAY = b + "/aktuator/relay";
  T_LED = b + "/aktuator/led";
  T_PWM = b + "/aktuator/pwm";
  T_RESET = b + "/aktuator/reset";
  S_RELAY = b + "/status/relay";
  S_PWM = b + "/status/pwm";

  connectWiFi();
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(callback);
}

void loop() {
  if (!mqtt.connected()) connectMQTT();
  mqtt.loop();

  if (millis() - lastPub >= INTERVAL_MS) {
    lastPub = millis();
    float t = dht.readTemperature();
    if (isnan(t)) {
      Serial.println("Gagal baca DHT22");
    } else {
      mqtt.publish(T_SUHU.c_str(), String(t, 1).c_str());
      Serial.printf("Suhu: %.1f C\n", t);
    }
  }
}
