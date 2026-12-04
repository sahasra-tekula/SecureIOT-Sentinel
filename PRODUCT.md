# SecureIoT Sentinel

SecureIoT Sentinel helps a local IoT administrator register one physical ESP32 CCTV device and multiple explicitly simulated identities, inspect heartbeat traffic, control confirmed hardware operating modes, investigate deterministic detections, and read evidence-based incident explanations.

## Users and use

An administrator works at a desktop in a security lab, with occasional mobile checks. The main task is to identify unexpected device activity, inspect its evidence, and decide what to investigate. A first run must show genuine empty states, never invented activity. Software-generated traffic is labeled controlled test traffic.

## Scope and truth

One ESP32 DevKit V1 sends HTTP JSON over Wi-Fi. Unknown identities, reported MAC mismatches, and excessive communication produce persistent incidents. Client-reported identity cannot verify physical MAC spoofing. DHCP address changes alone are not threats. Analysis is advisory and cannot modify detection, authorize a device, or block network traffic. This application monitors submitted heartbeats, not all LAN packets.

## Stack

Separate FastAPI/Python backend and React/Vite/JavaScript frontend; SQLite; Tailwind CSS; Axios; React Router; Recharts; Lucide; WebSockets; Arduino C++. Optional backend-only OpenAI Responses integration with deterministic fallback. Local installation and LAN hardware integration are the requested deliverable.

## Brand commitments

Dark navy and charcoal, blue and cyan accents, semantic red/orange/green, professional readable typography, sidebar and top navigation, responsive tables, restrained motion. User confirmed the supplied brief as written and chose direct code implementation.

## Success

The API persists detections and pending commands across restarts; classifications and deduplication are tested. The original six pages plus Simulation Lab and Network Topology use actual API data. Auxiliary phone-browser and laptop clients submit CONTROLLED_TEST heartbeats to the real endpoint. Administrators can register/revoke trust, inspect command delivery, investigate and resolve incidents, and use existing analysis. A requested mode is distinct from device-confirmed mode. Topology represents application participation, never automatic Wi-Fi discovery. Hardware checks and live LLM checks are reported only when actually performed; no new LLM work is included in this expansion.

