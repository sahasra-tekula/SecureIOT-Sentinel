#pragma once
#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <cJSON.h>
#include <atomic>
#include <time.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"

// Polling has its own task and HTTP clients; it cannot hold up the heartbeat loop.
class RemoteCommandChannel {
  struct Command { uint32_t id; int action; int64_t expires; };
  struct Ack { uint32_t id; int64_t expires; bool success; const char* error; };
  QueueHandle_t incoming = nullptr;
  QueueHandle_t outgoing = nullptr;
  std::atomic<bool> reportedBurst{false};
  uint32_t lastExecutedId = 0;
  String baseUrl;

  static void taskEntry(void* owner) { static_cast<RemoteCommandChannel*>(owner)->worker(); }

  bool beginHttp(HTTPClient& http, WiFiClient& client, const String& url) {
    http.setConnectTimeout(700);
    http.setTimeout(700);
    http.setReuse(false);
    if (!http.begin(client, url)) return false;
    http.addHeader("X-Device-Command-Token", DEVICE_COMMAND_TOKEN);
    return true;
  }

  bool sendAck(const Ack& ack) {
    char timestamp[32];
    time_t now = time(nullptr);
    struct tm utc;
    gmtime_r(&now, &utc);
    strftime(timestamp, sizeof(timestamp), "%Y-%m-%dT%H:%M:%SZ", &utc);
    cJSON* body = cJSON_CreateObject();
    if (!body) return false;
    cJSON_AddStringToObject(body, "device_id", DEVICE_ID);
    cJSON_AddStringToObject(body, "mac_address", WiFi.macAddress().c_str());
    cJSON_AddStringToObject(body, "ip_address", WiFi.localIP().toString().c_str());
    cJSON_AddStringToObject(body, "timestamp", timestamp);
    cJSON_AddStringToObject(body, "source", "DEVICE");
    cJSON_AddStringToObject(body, "communication_mode", reportedBurst.load() ? "BURST" : "NORMAL");
    cJSON_AddNumberToObject(body, "command_id", ack.id);
    cJSON_AddStringToObject(body, "status", ack.success ? "EXECUTED" : "FAILED");
    if (ack.error) cJSON_AddStringToObject(body, "error", ack.error);
    char* json = cJSON_PrintUnformatted(body);
    cJSON_Delete(body);
    if (!json) return false;
    WiFiClient client;
    HTTPClient http;
    bool complete = false;
    if (beginHttp(http, client, baseUrl + "/api/device/commands/ack")) {
      http.addHeader("Content-Type", "application/json");
      const int code = http.POST(String(json));
      Serial.printf("Remote command #%lu acknowledgement HTTP %d\n", static_cast<unsigned long>(ack.id), code);
      complete = code == 200 || code == 404 || code == 409 || code == 410;
    }
    http.end();
    cJSON_free(json);
    return complete;
  }

  void worker() {
    Ack pending{};
    bool hasAck = false;
    bool waitingForLoop = false;
    uint32_t lastPoll = 0;
    for (;;) {
      vTaskDelay(pdMS_TO_TICKS(100));
      if (WiFi.status() != WL_CONNECTED || time(nullptr) < 1700000000) continue;
      if (xQueueReceive(outgoing, &pending, 0) == pdTRUE) { hasAck = true; waitingForLoop = false; }
      if (millis() - lastPoll < 2000) continue;
      lastPoll = millis();
      if (hasAck) {
        if (sendAck(pending) || time(nullptr) > pending.expires + 5) hasAck = false;
        continue;
      }
      if (waitingForLoop) continue;
      WiFiClient client;
      HTTPClient http;
      const String url = baseUrl + "/api/device/commands/pending?device_id=" + DEVICE_ID + "&mac_address=" + WiFi.macAddress();
      if (!beginHttp(http, client, url)) { http.end(); continue; }
      const int code = http.GET();
      if (code == 200 && http.getSize() <= 2048) {
        const String response = http.getString();
        if (response.length() <= 2048) {
          cJSON* root = cJSON_Parse(response.c_str());
          cJSON* item = root ? cJSON_GetObjectItemCaseSensitive(root, "command") : nullptr;
          cJSON* id = item ? cJSON_GetObjectItemCaseSensitive(item, "id") : nullptr;
          cJSON* action = item ? cJSON_GetObjectItemCaseSensitive(item, "command") : nullptr;
          cJSON* expiry = item ? cJSON_GetObjectItemCaseSensitive(item, "expires_at_unix") : nullptr;
          if (cJSON_IsNumber(id) && id->valuedouble > 0 && id->valuedouble <= 2147483647 &&
              cJSON_IsString(action) && cJSON_IsNumber(expiry)) {
            int operation = strcmp(action->valuestring, "NORMAL") == 0 ? 0 : strcmp(action->valuestring, "BURST") == 0 ? 1 : strcmp(action->valuestring, "STATUS") == 0 ? 2 : -1;
            if (operation >= 0) {
              Command command{static_cast<uint32_t>(id->valuedouble), operation, static_cast<int64_t>(expiry->valuedouble)};
              xQueueOverwrite(incoming, &command);
              waitingForLoop = true;
            }
          }
          cJSON_Delete(root);
        }
      } else if (code != 200) {
        Serial.printf("Remote polling HTTP %d; heartbeats continue. Check registration and command credential.\n", code);
      }
      http.end();
    }
  }

 public:
  void setReportedMode(bool burst) { reportedBurst.store(burst); }

  void begin() {
    if (!strlen(DEVICE_COMMAND_TOKEN)) { Serial.println("Remote commands disabled: no command credential. Serial modes still work."); return; }
    baseUrl = BACKEND_URL;
    const int suffix = baseUrl.indexOf("/api/device/heartbeat");
    if (suffix < 0) { Serial.println("Remote commands disabled: unexpected heartbeat URL."); return; }
    baseUrl.remove(suffix);
    incoming = xQueueCreate(1, sizeof(Command));
    outgoing = xQueueCreate(1, sizeof(Ack));
    if (!incoming || !outgoing) { Serial.println("Remote command queue allocation failed; heartbeat mode remains available."); return; }
    if (xTaskCreate(taskEntry, "sentinel-commands", 8192, this, 1, nullptr) != pdPASS) {
      Serial.println("Remote command task could not start; heartbeats continue.");
      return;
    }
    Serial.println("Remote command polling enabled (2 seconds). Firmware upload is required once for this feature.");
  }

  void process(void (*applyMode)(bool), void (*printDeviceStatus)()) {
    if (!incoming || !outgoing) return;
    Command command{};
    if (xQueueReceive(incoming, &command, 0) != pdTRUE) return;
    Ack ack{command.id, command.expires, true, nullptr};
    if (time(nullptr) >= command.expires) { ack.success = false; ack.error = "Command expired before execution."; }
    else if (command.id < lastExecutedId) { ack.success = false; ack.error = "Older command ignored."; }
    else if (command.id > lastExecutedId) {
      if (command.action == 2) printDeviceStatus();
      else applyMode(command.action == 1);
      lastExecutedId = command.id;
      Serial.printf("Executed remote command #%lu.\n", static_cast<unsigned long>(command.id));
    }
    // Duplicate deliveries are acknowledged without replaying mode changes.
    xQueueOverwrite(outgoing, &ack);
  }
};
