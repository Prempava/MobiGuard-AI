# Architecture
React/TypeScript web (Flutter later) -> FastAPI -> PostgreSQL/PostGIS (source of truth)
FastAPI -> vision worker (OpenCV, YOLO) | routing service (OSRM or openrouteservice) | Hindsight | LangGraph assistant

# Design decisions
- Hindsight extracts facts rather than storing text verbatim, so status and coordinates live in PostgreSQL.
- Recall is not geospatial: PostGIS picks nearby incidents, then recall filters by incident tags.
- LangGraph is the proposed orchestrator; added at Phase 7.

# Needed from you
- Hindsight: an LLM key (self-hosted) or a Hindsight Cloud API key
- A routing service choice or key
- Pothole model weights or a labelled dataset (standard COCO YOLO has no pothole class)

# Folders
apps/web, apps/mobile, services/{api,memory,vision,ai-engine,workers}, database, infrastructure, docs, tests
(created only as they are filled)

# MVP checklist (each item ships with its tests)
- [ ] Foundation (partly: health endpoint, compose file; web app and migrations pending)
- [ ] Auth, profile, transport mode
- [ ] Map, location, destination, routes
- [ ] Incident reporting and verification (rules done; API and database pending)
- [ ] Video upload, pothole detection, location
- [ ] Road and personal memory (adapter done; live test and deletion pending)
- [ ] Hazard warnings and alternative routes
- [ ] AI assistant
- [ ] Evidence demo, simulated emergency, admin dashboard
