# Visual system

The dashboard is a quiet operations console: charcoal navy surfaces, crisp cool borders, cyan for active controls, and signal colors for threat states. The opening view prioritizes network state, telemetry volume, recent alerts, and incident intelligence.

Use self-hosted IBM Plex Sans for UI and IBM Plex Mono for identities, timestamps, and measurements. Typography is a fixed compact scale; one primary heading per route. Use Lucide at a consistent 1.7 stroke weight.

Layout: a 232px sidebar, 72px top bar, generous 28px content gutter, bounded content at 1600px. Metrics form one divided strip rather than unrelated cards. Main panels use 12px corners with a single border and no decorative glow. Controls use 7px corners. Status badges use compact pills with text and an indicator. Dark is a supplied requirement appropriate to the lab monitoring scene.

The signature interaction is a persistent live event stream and connection state: WebSocket invalidations refresh aggregate queries, a pause control freezes only the visible monitoring stream, and a disconnected state remains explicit. Use 160–200ms feedback for controls and an entry reveal for newly received alerts. Respect reduced motion.

Mobile: collapse navigation into a native dialog, stack overview panels, scroll wide tables within their own regions, retain visible labels, and preserve usable touch targets. Empty charts show honest zero baselines with a visible explanation. Never render fabricated chart points.

Multi-device expansion reuses this system: eight primary navigation entries, origin labels on inventory rows, compact physical command details with separate requested/delivery/confirmed state, an explicit simulation disclosure, and a keyboard-operable node-link topology with a list alternative. Grey represents offline activity while the last classification stays visible. Graph links show recorded traffic; LAN context is clearly qualified. Browser-client controls remain readable at 320px without page-level overflow. No new fonts, icon set, graph dependency, or decorative chart data is introduced.

