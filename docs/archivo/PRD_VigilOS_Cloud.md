# PRD VIGILOS - CLOUD CORE ENGINE (GOOGLE CLOUD)
**Target:** Deploy to Google Cloud Run / Cloud SQL
**Privacy Framework:** Privacy-by-Design / Business Context Enrichment

## 1. CORE OPERATIONAL ENGINE
* **IA Perception:** Interface with Gemini 2.0 Flash (Google AI Studio Key) to analyze Base64 snapshots coming from the edge bridge.
* **Web Intelligence:** Consumes Bright Data SERP API to enrich context based strictly on the declared Provider/Company name (News & Corporate existence verification).
* **Database Ledger:** Handles users, active visits logs, personas registry, and immutable audit logs inside PostgreSQL (Cloud SQL).

## 2. API ENDPOINTS
* `POST /api/v1/visita/nueva` -> Main ingestion endpoint for NativelyAI app.
* `POST /api/v1/visita/upload-snapshot` -> Receives the Base64 image payload from the local tunnel.
* `GET /health` -> Cloud service status.