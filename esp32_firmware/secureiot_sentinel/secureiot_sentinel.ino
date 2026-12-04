/*
 * SecureIoT Sentinel — one ESP32 DevKit V1, Arduino ESP32 core 3.x.
 * Configure config.h. Serial Monitor: 115200 baud, Newline or Both NL & CR.
 * Commands: NORMAL (5 s), BURST (200 ms), STATUS.
 * No administrator password or LLM API key belongs on the board.
 */
#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <time.h>
#include <cstring>
#include "config.h"
#include "remote_commands.h"

RemoteCommandChannel remoteCommands;

// Exact backend/schemas.py Heartbeat contract. All identity/time values below
// are read at runtime. The DEVICE source is explicit, rather than implicit.
constexpr char HEARTBEAT_JSON_FORMAT[] =
    "{\"device_id\":\"%s\",\"mac_address\":\"%s\",\"ip_address\":\"%s\",\"timestamp\":\"%s\",\"communication_mode\":\"%s\",\"source\":\"DEVICE\"}";

constexpr size_t PAYLOAD_CAPACITY = 384;
constexpr size_t COMMAND_CAPACITY = 32;
constexpr time_t MIN_VALID_UTC = 1700000000;  // Reject the unsynchronized epoch.

bool burstMode = false;
bool wifiConfigured = false;
bool clockWasReady = false;
bool commandOverflow = false;
char commandBuffer[COMMAND_CAPACITY] = {};
size_t commandLength = 0;
uint32_t lastHeartbeatAt = 0;
uint32_t lastReconnectAt = 0;
uint32_t lastClockRetryAt = 0;
uint32_t lastClockNoticeAt = 0;
uint32_t heartbeatAttempts = 0;
wl_status_t previousWiFiStatus = WL_NO_SHIELD;

const char* modeName() {
  return burstMode ? "BURST" : "NORMAL";
}

uint32_t heartbeatInterval() {
  return burstMode ? BURST_INTERVAL_MS : NORMAL_INTERVAL_MS;
}

const char* wifiStatusName(wl_status_t status) {
  switch (status) {
    case WL_CONNECTED: return "connected";
    case WL_NO_SSID_AVAIL: return "SSID not found (check 2.4 GHz Wi-Fi)";
    case WL_CONNECT_FAILED: return "connection failed (check Wi-Fi credentials)";
    case WL_CONNECTION_LOST: return "connection lost";
    case WL_DISCONNECTED: return "disconnected";
    case WL_IDLE_STATUS: return "connecting";
    default: return "not ready";
  }
}

bool utcTimestamp(char* output, size_t capacity) {
  const time_t now = time(nullptr);
  if (now < MIN_VALID_UTC) return false;
  struct tm utc;
  if (gmtime_r(&now, &utc) == nullptr) return false;
  return strftime(output, capacity, "%Y-%m-%dT%H:%M:%SZ", &utc) > 0;
}

void printStatus() {
  char timestamp[32];
  const bool hasTime = utcTimestamp(timestamp, sizeof(timestamp));
  Serial.printf("\nDevice: %s | Mode: %s | Target interval: %lu ms\n",
                DEVICE_ID, modeName(), static_cast<unsigned long>(heartbeatInterval()));
  Serial.printf("Wi-Fi: %s\n", wifiStatusName(WiFi.status()));
  Serial.printf("Actual station MAC: %s\n", WiFi.macAddress().c_str());
  Serial.printf("Local device IP: %s\n", WiFi.localIP().toString().c_str());
  if (WiFi.status() == WL_CONNECTED) Serial.printf("Signal: %d dBm\n", WiFi.RSSI());
  Serial.printf("Backend: %s\n", BACKEND_URL);
  Serial.printf("UTC: %s\n", hasTime ? timestamp : "waiting for NTP synchronization");
  Serial.printf("Ingest token: %s (value is never printed)\n",
                strlen(DEVICE_API_TOKEN) ? "configured" : "not configured");
  Serial.printf("Heartbeat attempts: %lu\n\n", static_cast<unsigned long>(heartbeatAttempts));
}

void setMode(bool burst) {
  burstMode = burst;
  remoteCommands.setReportedMode(burst);
  // Unsigned subtraction is wrap-safe. Make the next loop send immediately.
  lastHeartbeatAt = millis() - heartbeatInterval();
  Serial.printf("Mode: %s | Heartbeat target: every %lu ms\n", modeName(),
                static_cast<unsigned long>(heartbeatInterval()));
  if (burstMode) Serial.println("BURST is a deliberate rate test. Send NORMAL to finish.");
}

void handleSerial() {
  while (Serial.available() > 0) {
    const char input = static_cast<char>(Serial.read());
    if (input == '\n' || input == '\r') {
      if (commandOverflow) {
        Serial.println("Command too long; discarded. Use NORMAL, BURST, or STATUS.");
      } else if (commandLength > 0) {
        commandBuffer[commandLength] = '\0';
        String command(commandBuffer);
        command.trim();
        command.toUpperCase();
        if (command == "NORMAL") setMode(false);
        else if (command == "BURST") setMode(true);
        else if (command == "STATUS") printStatus();
        else Serial.println("Unknown command. Use NORMAL | BURST | STATUS.");
      }
      commandLength = 0;
      commandOverflow = false;
    } else if (!commandOverflow && commandLength < COMMAND_CAPACITY - 1) {
      commandBuffer[commandLength++] = input;
    } else {
      commandOverflow = true;
    }
  }
}

void beginClockSync() {
  configTime(0, 0, NTP_SERVER_PRIMARY, NTP_SERVER_SECONDARY);
  lastClockRetryAt = millis();
  Serial.println("Requesting UTC time using NTP; no invented timestamp will be sent.");
}

void maintainWiFi() {
  if (!wifiConfigured) return;
  const wl_status_t status = WiFi.status();
  const uint32_t now = millis();
  if (status != previousWiFiStatus) {
    Serial.printf("Wi-Fi status: %s\n", wifiStatusName(status));
    previousWiFiStatus = status;
    if (status == WL_CONNECTED) {
      beginClockSync();
      printStatus();
      lastHeartbeatAt = now - heartbeatInterval();
    }
  }
  if (status != WL_CONNECTED && now - lastReconnectAt >= RECONNECT_INTERVAL_MS) {
    lastReconnectAt = now;
    Serial.println("Retrying Wi-Fi connection...");
    WiFi.reconnect();  // Non-blocking; Serial commands continue to be processed.
  }
}

void maintainClock() {
  if (WiFi.status() != WL_CONNECTED) return;
  char timestamp[32];
  if (utcTimestamp(timestamp, sizeof(timestamp))) {
    if (!clockWasReady) {
      Serial.printf("UTC clock synchronized: %s\n", timestamp);
      clockWasReady = true;
      lastHeartbeatAt = millis() - heartbeatInterval();
    }
    return;
  }
  const uint32_t now = millis();
  if (now - lastClockNoticeAt >= 5000) {
    lastClockNoticeAt = now;
    Serial.println("Waiting for NTP. Check DNS/UDP 123 or configure a reachable NTP server.");
  }
  if (now - lastClockRetryAt >= NTP_RETRY_INTERVAL_MS) beginClockSync();
}

void explainHttpFailure(int code) {
  switch (code) {
    case 401:
      Serial.println("Check DEVICE_API_TOKEN against backend/.env; admin credentials are not used here.");
      break;
    case 404:
      Serial.println("Check the exact path: /api/device/heartbeat (singular device).");
      break;
    case 422:
      Serial.println("Backend rejected the JSON. Check the response body for field validation errors.");
      break;
    case 307: case 308:
      Serial.println("Unexpected redirect; use the exact heartbeat URL without a trailing slash.");
      break;
    default:
      if (code >= 500) Serial.println("Backend error; inspect the FastAPI terminal and retry.");
      break;
  }
}

void sendHeartbeat() {
  char timestamp[32];
  if (!utcTimestamp(timestamp, sizeof(timestamp))) return;

  const String mac = WiFi.macAddress();
  const String localIp = WiFi.localIP().toString();
  char payload[PAYLOAD_CAPACITY];
  const int written = snprintf(payload, sizeof(payload), HEARTBEAT_JSON_FORMAT,
                               DEVICE_ID, mac.c_str(), localIp.c_str(), timestamp, modeName());
  if (written < 0 || static_cast<size_t>(written) >= sizeof(payload)) {
    Serial.println("Heartbeat JSON exceeded its buffer; request skipped safely.");
    return;
  }

  WiFiClient client;
  HTTPClient http;
  http.setConnectTimeout(HTTP_CONNECT_TIMEOUT_MS);
  http.setTimeout(HTTP_READ_TIMEOUT_MS);
  http.setReuse(false);
  if (!http.begin(client, BACKEND_URL)) {
    Serial.println("Cannot initialize HTTP. Check http://<PC IPv4>:8000/api/device/heartbeat.");
    http.end();
    return;
  }
  http.addHeader("Content-Type", "application/json");
  if (strlen(DEVICE_API_TOKEN)) http.addHeader("X-Device-Token", DEVICE_API_TOKEN);

  ++heartbeatAttempts;
  Serial.printf("\nHeartbeat #%lu | %s | MAC %s | IP %s\n",
                static_cast<unsigned long>(heartbeatAttempts), modeName(), mac.c_str(), localIp.c_str());
  const uint32_t requestStarted = millis();
  const int code = http.POST(reinterpret_cast<uint8_t*>(payload), static_cast<size_t>(written));
  if (code > 0) {
    Serial.printf("HTTP response code: %d\n", code);
    Serial.print("Response body: ");
    Serial.println(http.getString());
    if (code < 200 || code >= 300) explainHttpFailure(code);
  } else {
    Serial.printf("HTTP transport failure (%d): %s\n", code, HTTPClient::errorToString(code).c_str());
    Serial.printf("Check URL %s; FastAPI must listen on 0.0.0.0:8000 and private-network TCP 8000 must be allowed.\n", BACKEND_URL);
  }
  http.end();
  Serial.printf("Request elapsed: %lu ms\n", static_cast<unsigned long>(millis() - requestStarted));
}

void setup() {
  Serial.begin(115200);
  Serial.println("\nSecureIoT Sentinel | ESP32 DevKit V1 | NORMAL mode");
  Serial.println("Commands: NORMAL | BURST | STATUS. Set Serial Monitor to Newline.");
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.setSleep(false);  // USB-powered lab device: reduce latency for the 200 ms test.

wifiConfigured = strlen(WIFI_SSID) > 0 &&
                 strlen(WIFI_PASSWORD) > 0;
  printStatus();
  if (!wifiConfigured) {
    Serial.println("Wi-Fi placeholders are still present. Edit config.h and upload again.");
    return;
  }
  Serial.println("Connecting to configured Wi-Fi (credentials are not printed)...");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  lastReconnectAt = millis();
  remoteCommands.begin();
}

void loop() {
  handleSerial();
  remoteCommands.process(setMode, printStatus);
  maintainWiFi();
  maintainClock();
  const uint32_t now = millis();
  if (wifiConfigured && WiFi.status() == WL_CONNECTED &&
      now - lastHeartbeatAt >= heartbeatInterval()) {
    lastHeartbeatAt = now;
    sendHeartbeat();
  }
  // HTTP is sequential and bounded by timeouts. Slow requests reduce the
  // achieved rate; do not queue catch-up requests or invent timestamps.
  delay(1);
}

