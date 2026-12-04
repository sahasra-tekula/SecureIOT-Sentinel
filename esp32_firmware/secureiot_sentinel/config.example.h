#pragma once
#include <stdint.h>

// Copy to config.h, then edit that ignored local file. Never commit real secrets.
constexpr char WIFI_SSID[] = "YOUR_2_4_GHZ_WIFI";
constexpr char WIFI_PASSWORD[] = "YOUR_WIFI_PASSWORD";
// Your computer's LAN IPv4, not the ESP32 address and not localhost.
constexpr char BACKEND_URL[] = "http://192.168.29.38:8000/api/device/heartbeat";
constexpr char DEVICE_ID[] = "CCTV-ESP32-01";
// Optional: match DEVICE_API_TOKEN in backend/.env. No administrator or LLM key.
constexpr char DEVICE_API_TOKEN[] = "";
// Separate board polling/ack credential; generated locally by configure_device_control.py.
constexpr char DEVICE_COMMAND_TOKEN[] = "";
constexpr char NTP_SERVER_PRIMARY[] = "pool.ntp.org";
constexpr char NTP_SERVER_SECONDARY[] = "time.nist.gov";
constexpr uint32_t NORMAL_INTERVAL_MS = 5000;
constexpr uint32_t BURST_INTERVAL_MS = 200;
constexpr uint32_t RECONNECT_INTERVAL_MS = 10000;
constexpr uint32_t NTP_RETRY_INTERVAL_MS = 30000;
constexpr uint16_t HTTP_CONNECT_TIMEOUT_MS = 1500;
constexpr uint16_t HTTP_READ_TIMEOUT_MS = 1500;

