<div align="center">
  <!-- Custom SVG Logo (works in GitHub Light & Dark mode) -->
  <svg width="88" height="88" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect width="100" height="100" rx="22" fill="#0F172A"/>
    <path d="M50 18L78 34V66L50 82L22 66V34L50 18Z" stroke="#22C55E" stroke-width="5" stroke-linejoin="round"/>
    <path d="M36 52C36 41 46 33 62 33C62 49 54 59 43 59C39 59 36 56 36 52Z" fill="#22C55E"/>
    <path d="M36 63L51 48" stroke="#86EFAC" stroke-width="4" stroke-linecap="round"/>
  </svg>

  <h1>🌱 EcoCache AI</h1>
  <p><strong>Universal Semantic AI Caching Infrastructure for Sustainable Inference</strong></p>

  <p>
    <img src="https://img.shields.io/badge/Hackathon-2026_Build-22C55E?style=for-the-badge&logo=devpost&logoColor=white" alt="Hackathon" />
    <img src="https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
    <img src="https://img.shields.io/badge/Redis-L1_Cache-DC382D?style=for-the-badge&logo=redis&logoColor=white" alt="Redis" />
    <img src="https://img.shields.io/badge/pgvector-Semantic_Search-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white" alt="pgvector" />
    <img src="https://img.shields.io/badge/Gemini-Fallback_LLM-4285F4?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini" />
    <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License" />
  </p>

  <p>
    <a href="#-how-it-works">How It Works</a> •
    <a href="#-dashboard--prototype-features">Dashboard</a> •
    <a href="#-benchmarks--sustainability-impact">Sustainability</a> •
    <a href="#-quickstart">Quickstart</a> •
    <a href="#-tech-stack">Tech Stack</a>
  </p>
</div>

---

## 💡 The Problem & Solution
Every day, AI applications re-run full LLM inference on identical or paraphrased prompts—burning unnecessary GPU compute, latency budget, energy, and cooling water.

**EcoCache AI** sits between your application and **Gemini** to resolve exact prompts in memory via **Redis**, match semantically similar prompts via **Sentence Transformers + Supabase `pgvector`**, fall back to Gemini only on cache misses, and log real-time latency alongside **estimated** energy and water savings.

## ✨ Key Features
- **Two-Tier Caching Engine:** Combines deterministic **L1 Redis exact match** lookup with **L2 `pgvector` semantic similarity** search (configurable cosine similarity threshold, e.g., `≥ 0.90`).
- **Gemini Fallback & Cache Indexing:** Routes cache misses to Gemini and stores eligible responses so future similar queries are served without re-running model inference.
- **Transparent Sustainability Accounting:** Tracks avoided LLM inference calls and computes **modeled estimates** for avoided energy (~`0.44 Wh` per hit) and cooling water (~`1.15 mL` per hit), clearly separated from direct hardware meter readings.
- **Interactive Landing Page & SaaS Telemetry Dashboard:** Includes a 4-stage interactive pipeline flow, 6 dashboard views (**Overview**, **Cache Analytics**, **Request History**, **Environmental Impact**, **API Playground**, and **Settings**), a request inspection drawer, and a live `POST` playground mode that never fabricates responses if the backend is offline.

## ⚙️ How It Works
```mermaid
flowchart LR
    A[User / Web App Prompt] --> B[FastAPI Gateway]
    B --> C{L1 Redis Exact Match?}
    C -- Yes (~2.8ms) --> F[Return Cached Response]
    C -- No --> D{L2 pgvector Semantic Hit >= Threshold?}
    D -- Yes (~18.4ms) --> F
    D -- No --> E[Gemini API Inference]
    E --> G[Store Embedding + Response]
    G --> H[Return Fresh Response]
    F --> I[Log Latency & Est. Wh / mL Avoided]
```

## 📊 Benchmarks & Sustainability Impact
> *Note: Values marked `(fixture)` below come from the frontend prototype's local development fixtures (`DEMO_FIXTURE_DATA`) for UI preview—replace them with your live FastAPI + Redis + `pgvector` + Gemini benchmark run.*

| Metric | Baseline / Without Cache | With EcoCache AI | Notes |
| :--- | :---: | :---: | :--- |
| **L1 Redis Exact Hit Latency** | — | `~2.8 ms` *(fixture)* | Sub-5ms in-memory lookup |
| **L2 Semantic Hit Latency** | — | `~18.4 ms` *(fixture)* | Embeddings + `pgvector` cosine lookup |
| **Cache Miss (Gemini Inference)** | `~840–940 ms` *(fixture)* | `~848 ms` *(fixture)* | Only invoked on misses |
| **Cache Hit Rate** | `0%` | `68.4%` *(fixture)* | `39.2%` Redis + `29.2%` semantic |
| **Est. Energy Avoided / Hit** | — | `~0.44 Wh` *(modeled)* | `14.72 kWh` est. across `33,460` hits *(fixture)* |
| **Est. Cooling Water Avoided / Hit** | — | `~1.15 mL` *(modeled)* | `38.48 L` est. across `33,460` hits *(fixture)* |

## 🖥️ Dashboard & Prototype Features
The included frontend prototype (`ecocache_ai_frontend_prototype.html`) provides a complete interface ready to wire to your FastAPI server:
- **Overview:** 7 KPI cards (total requests, hits, misses, hit rate, estimated inference avoided, estimated kWh saved, estimated liters saved), 24h hit/miss activity chart, cache ratio bars, and recent requests table.
- **Cache Analytics:** Total cache entries, average cosine similarity, Tier 1 Redis vs. Tier 2 `pgvector` comparison, similarity score distribution buckets, and tier latency comparison.
- **Request History:** Search by prompt or request ID, filter by `HIT`/`MISS` and provider (`EcoCache`/`Gemini`), sort by timestamp or latency, paginate, and click any row to open the slide-over **Request Inspection** JSON drawer.
- **Environmental Impact:** Explicit estimation disclaimer, energy/water/avoided-call cards, 7-day modeled trend chart, and calculation equations.
- **API Playground & Settings:** Switch between **Fixture Inspector** and live **FastAPI Backend** `POST` calls (configurable base URL, query endpoint path, and similarity threshold) without exposing provider API keys in client code.

## 🚀 Quickstart

### 1. Run the Frontend Prototype Immediately
Open `ecocache_ai_frontend_prototype.html` directly in any modern browser to explore the landing page, interactive architecture steps, dashboard tabs, and fixture data—no build step required.

### 2. Connect Your FastAPI Backend
```bash
# 1. Clone the repository
git clone [https://github.com/YOUR_USERNAME/EcoCache.AI.git](https://github.com/YOUR_USERNAME/EcoCache.AI.git)
cd EcoCache.AI

# 2. Install backend dependencies & configure environment
pip install -r requirements.txt
cp .env.example .env

# 3. Start the FastAPI server (default: http://localhost:8000)
uvicorn app.main:app --reload
```

### Test a Cache Query via API
```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Explain how semantic AI caching reduces redundant LLM inference.",
    "similarity_threshold": 0.90
  }'
```

## 🛠️ Tech Stack
<p align="left">
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/html5/html5-original.svg" alt="HTML5" width="38" height="38"/>
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/css3/css3-original.svg" alt="CSS3" width="38" height="38"/>
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/react/react-original.svg" alt="React" width="38" height="38"/>
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/nextjs/nextjs-original.svg" alt="Next.js" width="38" height="38"/>
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/python/python-original.svg" alt="Python" width="38" height="38"/>
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/fastapi/fastapi-original.svg" alt="FastAPI" width="38" height="38"/>
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/redis/redis-original.svg" alt="Redis" width="38" height="38"/>
  <img src="https://raw.githubusercontent.com/devicons/devicon/master/icons/postgresql/postgresql-original.svg" alt="PostgreSQL / pgvector" width="38" height="38"/>
## 👥 Team & License

<p align="left">
  <img src="https://img.shields.io/badge/Event-Trinity_International_College_(Pre--Hackathon)-22C55E?style=for-the-badge&logo=devpost&logoColor=white" alt="Trinity International College Pre-Hackathon" />
  <img src="https://img.shields.io/badge/License-MIT-0F172A?style=for-the-badge" alt="MIT License" />
</p>

| Team Member | Role | Instagram |
| :--- | :--- | :--- |
| **Swastik Shakya** | Full-Stack / AI Architecture | `[@swastikranoutofideas](https://instagram.com/swastikranoutofideas)` |
| **Nabeek Shrestha** | Backend & Caching Pipeline | `[@nabeek.13](https://instagram.com/nabeek.13)` |
| **Amul Lamichhane** | Frontend & Telemetry UI | `[@aamul_lamichhane](https://instagram.com/aamul_lamichhane)` |
| **Jason Tiwari** | Semantic Search & Evaluation | `[@Raded0head](https://instagram.com/Raded0head)` |

> Built with 💚 at **Trinity International College (Pre-Hackathon)** •


