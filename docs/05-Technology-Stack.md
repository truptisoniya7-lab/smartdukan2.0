# Smart Dukan 2.0 — Technology Stack

---

## 1. Stack at a Glance

| Layer | Technology |
|---|---|
| Frontend | **React 18** + Vite + TypeScript |
| Visual effects | Three.js / react-three-fiber, tsParticles, Framer Motion |
| Backend | **Python 3.12** + **FastAPI** + Uvicorn |
| Database | **PostgreSQL 16** + **SQLAlchemy 2.0 (async)** + **Alembic** |
| Cache / Queue / Realtime | Redis 7 (`redis-py`), background workers (planned), Socket.IO (planned) |
| Infra | Docker, GitHub Actions, Nginx, AWS (or Railway/Render for pilot) |

---

## 2. Frontend

### 2.1 Core

| Package | Version | Purpose |
|---|---|---|
| `react`, `react-dom` | ^18.3 | UI runtime |
| `typescript` | ^5.5 | Type safety |
| `vite` | ^5.4 | Dev server + build (esbuild/Rollup, near-instant HMR) |
| `react-router-dom` | ^6.26 | Routing, lazy routes, data loaders |

**Why Vite over CRA/Next:** the app is an authenticated SPA — SEO matters only for the landing page, which is prerendered at build time. Vite gives the fastest iteration loop, and the WebGL-heavy landing benefits from precise control over chunking that a framework's conventions would fight.

### 2.2 State & data

| Package | Purpose |
|---|---|
| `@tanstack/react-query` ^5 | Server state, caching, background refetch, optimistic updates |
| `zustand` ^4.5 | Cart, session, UI preferences; persisted middleware |
| `react-hook-form` ^7 + `@hookform/resolvers` | Forms |
| `zod` ^3 | Frontend form and payload validation (mirrors backend Pydantic v2 schemas) |
| `axios` ^1.7 | HTTP client with interceptors for auth refresh |
| `socket.io-client` ^4.7 | Realtime channels |

### 2.3 Visual & particle effects

| Package | Role |
|---|---|
| `framer-motion` ^11 | Page transitions, shared-layout animation, scroll-linked motion, spring physics |
| `three` ^0.168 | WebGL renderer |
| `@react-three/fiber` ^8 | React reconciler for Three.js — declarative scenes |
| `@react-three/drei` ^9 | Helpers: `Points`, `Float`, `Environment`, `Html` |
| `@react-three/postprocessing` | Bloom, chromatic aberration for the hero glow |
| `@tsparticles/react` + `@tsparticles/slim` | 2D interactive particle layer, cheap fallback for low-power devices |
| `lenis` | Smooth scroll driving the landing narrative |
| `lottie-react` | Vector micro-animations (empty states, success ticks) |
| `canvas-confetti` | Order-confirmed celebration |
| `maplibre-gl` | Live delivery map (open-source, no vendor lock) |
| `recharts` ^2 | Animated dashboard charts |
| `d3-scale`, `d3-shape` | Custom chart geometry where Recharts is too rigid |

**Effect-to-scene mapping**

| Scene | Stack used |
|---|---|
| Hero particle field | react-three-fiber instanced `Points`, custom GLSL shader, mouse-repulsion uniform |
| Cursor connection web | tsParticles slim, `links` mode |
| Scroll reveals | Framer Motion `whileInView` + stagger variants |
| Order flow animation | SVG path + `motion.circle` with `pathOffset` |
| Live delivery | MapLibre marker + interpolation tween + Framer pulse ring |
| AI insight charts | Recharts animated `Area` + `useSpring` counters |
| Page transitions | Framer `AnimatePresence` with route-keyed exit |

**Performance tooling:** `@react-three/fiber` `frameloop="demand"` where possible, `stats.js` in dev, a custom `useDeviceTier()` hook gating effect quality, bundle analysis via `rollup-plugin-visualizer`.

### 2.4 Styling & UI

| Package | Purpose |
|---|---|
| `tailwindcss` ^3.4 | Utility styling, design tokens in config |
| `class-variance-authority` + `tailwind-merge` | Variant-driven component API |
| `shadcn/ui` (Radix primitives) | Accessible dialogs, menus, tooltips |
| `lucide-react` | Icons |
| `@fontsource-variable/*` | Self-hosted variable fonts (no third-party font CDN, keeps CSP tight) |

### 2.5 Quality

`vitest` + `@testing-library/react` (unit), `msw` (API mocking), `playwright` (E2E), `eslint` + `prettier`, `@axe-core/playwright` (accessibility), Lighthouse CI budget enforced in the pipeline.

---

## 3. Backend (Python)

### 3.1 Core

| Package | Version | Purpose |
|---|---|---|
| `python` | 3.12 | Runtime |
| `fastapi` | >=0.115 | Async HTTP framework + automatic OpenAPI docs (`/docs`) |
| `uvicorn[standard]` | >=0.32 | ASGI server (runs on port `4000`) |
| `pydantic` | >=2.9 | Request/response validation with `CamelModel` JSON aliasing |
| `pydantic-settings` | >=2.6 | `.env` loading + typed config validation |

**Why FastAPI:** puts the API and AI demand-forecasting stack in a single language (Python), delivers async I/O with native OpenAPI documentation, and replaces manual Zod middleware with declarative Pydantic v2 validation.

### 3.2 Data & infrastructure packages

| Package | Purpose |
|---|---|
| `sqlalchemy[asyncio]` >=2.0 + `asyncpg` | Async PostgreSQL ORM, native `with_for_update()` row locking |
| `alembic` >=1.14 | Database schema migrations |
| `redis` >=5.2 (`redis.asyncio`) | Async Redis client (cache, GEO, pub/sub) |
| `structlog` >=24.4 | Structured logging |
| `python-socketio` *(planned)* | Realtime WebSocket gateway |
| `@opentelemetry` / `opentelemetry-*` *(planned)* | Distributed tracing |
| `prometheus-fastapi-instrumentator` *(planned)* | Metrics endpoint |

### 3.3 Security packages

| Package | Purpose |
|---|---|
| Custom `RequestContextMiddleware` | `X-Request-Id` + security headers (`nosniff`, `DENY`, HSTS, `Referrer-Policy`) |
| FastAPI `CORSMiddleware` | Strict origin allowlist with credentials |
| `pyjwt[crypto]` >=2.9 | `RS256` access tokens using `keys/private.pem` & `keys/public.pem` |
| `argon2-cffi` >=23.1 | `Argon2id` password hashing (`memory_cost=65536, time_cost=3, parallelism=4`) |
| `bcrypt` >=4.2 | OTP hashing (10 rounds) |
| `slowapi` / Redis sliding window *(planned)* | Distributed rate limiting |

### 3.4 Integrations

| Concern | Choice |
|---|---|
| Payments | Razorpay (India-first) — Stripe adapter behind the same interface |
| SMS / OTP | MSG91 or Twilio |
| WhatsApp notifications | WhatsApp Business Cloud API |
| Push | Firebase Cloud Messaging |
| Maps / geocoding / routing | MapLibre + OpenStreetMap tiles; Mapbox Directions or OSRM for routing |
| Email | Resend or AWS SES |
| Object storage | AWS S3 / Cloudflare R2 |
| Weather (forecast feature) | Open-Meteo (free, no key) |

### 3.5 AI / ML layer

| Component | Technology |
|---|---|
| Baseline forecasting | Python: `statsmodels` / Holt-Winters exponential smoothing |
| Advanced forecasting | Python: `pandas`, `scikit-learn`, `lightgbm`, `prophet` (optional) |
| Feature store | PostgreSQL tables + materialised views |
| Model registry | MLflow (or versioned artefacts in S3 for the pilot) |
| Orchestration | Python background worker (ARQ / Celery over Redis, planned) |
| Optional LLM insights | Natural-language summaries of dashboard data |

Because the main API is now Python/FastAPI, forecasting integrates natively with no Node ↔ Python language boundary.

### 3.6 Testing

`pytest` + `pytest-asyncio` + `httpx` (unit and API contract tests), `ruff` (linting/formatting), `backend/scripts/seed.py` for deterministic fixtures.

---

## 4. Database

### 4.1 PostgreSQL 16

Chosen for: ACID guarantees (non-negotiable for inventory), row-level locking for the stock-check path, JSONB for flexible metadata, PostGIS for delivery zones, mature replication.

**Extensions**

| Extension | Use |
|---|---|
| `postgis` | Delivery zone polygons, radius queries |
| `pg_trgm` | Fuzzy product search |
| `pgcrypto` | Column-level encryption for PII |
| `timescaledb` | Time-series metrics hypertables |
| `pg_stat_statements` | Query performance analysis |

**Tuning notes:** connection pooling via SQLAlchemy (`pool_size=10, max_overflow=20, pool_pre_ping=True`) and PgBouncer (transaction mode) at multi-replica scale. Composite indexes on `(shopId, status, placedAt)` and `(shopId, availableQty)`. Partial index on `StockReservation(expiresAt) WHERE status = 'HELD'`.

### 4.2 SQLAlchemy 2.0 (async) + Alembic

| Capability | Use in this project |
|---|---|
| ORM mapping | Explicit table/column/enum mappings matching `prisma/schema.prisma` |
| Async driver | `asyncpg` (URL normalized automatically from `postgresql://` and `?schema=public` stripped) |
| Migrations | **Alembic** (`backend/alembic/`); `prisma/schema.prisma` kept as reference |
| Transactions | Async session transactions with native `.with_for_update()` row locking |
| Raw SQL escape hatch | `sqlalchemy.text()` with bound parameters (e.g. Haversine nearby shop query) |

### 4.3 Redis 7

Six distinct roles: background job queue backend, session/refresh-token caching, rate-limit counters, `GEOADD`/`GEOSEARCH` for live rider positions, Socket.IO pub/sub adapter, hot-path cache for shop catalogues. Persistence: AOF `everysec`; queue data is durable, cache data is expendable.

---

## 5. DevOps & Tooling

| Concern | Choice |
|---|---|
| Monorepo | pnpm workspaces (`frontend`, `packages/*`) + Python FastAPI (`backend`) |
| Containers | Docker multi-stage builds, distroless runtime image |
| Local dev | `docker compose` — Postgres, Redis, MinIO, Mailpit |
| CI/CD | GitHub Actions: lint → typecheck → test → build → scan → migrate → deploy |
| Hosting (pilot) | Railway / Render — fast to stand up |
| Hosting (scale) | AWS ECS Fargate + RDS + ElastiCache, or Kubernetes |
| Frontend hosting | Vercel / Cloudflare Pages + CDN |
| IaC | Terraform |
| Monitoring | Prometheus + Grafana, Sentry, Better Stack for uptime |
| Feature flags | Unleash (self-hosted) or a simple DB-backed flag table |

---

## 6. Repository Layout

```
smart-dukan/
├── frontend/               # React 18 + Vite + TypeScript SPA
├── backend/                # Python 3.12 + FastAPI + SQLAlchemy 2.0 + Alembic
│   ├── app/                # core, models, schemas, dependencies, modules
│   ├── alembic/            # database migrations
│   ├── scripts/seed.py     # Python seed script
│   └── tests/              # pytest suite
├── packages/
│   ├── shared/             # Frontend Zod schemas & shared TypeScript types
│   └── config/             # Shared tsconfig presets
├── prisma/                 # Reference schema.prisma & legacy seed.ts
├── scripts/                # Local dev helper scripts (embedded Postgres)
├── docs/                   # these documents
└── keys/                   # JWT RS256 key pair
```

---

## 7. Version Matrix

| Component | Version | Status |
|---|---|---|
| Python | 3.12 | current |
| FastAPI | >=0.115 | current |
| SQLAlchemy (async) | >=2.0 | current |
| Alembic | >=1.14 | current |
| React | 18.3 | current |
| PostgreSQL | 16 | current |
| Redis | 7.x | current |
| TypeScript (frontend) | 5.x | current |

---

## 8. Stack Rationale Summary

| Choice | Alternative considered | Why this one |
|---|---|---|
| React + Vite | Next.js | SPA with one prerendered marketing page; Vite's build control suits the WebGL bundle better |
| FastAPI (Python 3.12) | Express / NestJS | Unifies API and AI forecasting in Python, gives async I/O, Pydantic v2 validation, and auto OpenAPI docs |
| PostgreSQL | MongoDB | Inventory is money — needs transactions and row locks, not eventual consistency |
| SQLAlchemy 2.0 + Alembic | Prisma | Native async Python (`asyncpg`), first-class `with_for_update()` locking, and mature migration tooling |
| Redis | Postgres LISTEN/NOTIFY, RabbitMQ | One dependency covers queue, cache, geo, and pub/sub |
| Socket.IO | raw WebSocket, SSE | Rooms, reconnection, and fallback come free |
| Framer Motion + R3F | GSAP, Lottie-only | Declarative and React-idiomatic; animation state lives with component state |
| MapLibre | Google Maps | No per-load billing surprise; full styling control for the animated delivery view |
