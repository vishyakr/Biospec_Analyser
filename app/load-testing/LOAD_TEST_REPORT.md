# LabMetrica (React + Node.js) — Baseline Load Test Report

## 1. Test Configuration
- **Target Application:** LabMetrica React (production `dist/` bundle) + Node.js Express Backend (`server/index.js`)
- **Tool:** Locust `2.47.0` (headless mode)
- **Virtual Users:** 100 concurrent users (`-u 100`)
- **Spawn Rate:** 10 users/second (`-r 10`) — reaches full 100-user concurrency at t = 10 s
- **Test Duration:** 60 seconds continuous (`-t 1m`)
- **Think Time (`wait_time`):** `between(1, 3)` seconds (mean 2.0 s)
- **Authentication Strategy:** Dedicated allowlisted test accounts (`vishyakr@gmail.com`, `vishalk0062.sse@saveetha.com`) authenticated **once per user** in `on_start` via `POST /api/auth/login` (session cookie persisted per user; zero repeated OAuth flows).
- **Database Integrity:** Read-only workload; SHA-256 checksums of `ingredients.csv`, `ingredients.json`, and `stock.json` verified identical before and after test execution.

---

## 2. Executive Performance Summary (Measured Results)

### A. API-Only Workload (Strictly Excluding Static React Shell)
| Metric | Measured Value |
|---|---|
| **Total API Requests** | 2,783 |
| **Successful API Requests** | 2,783 |
| **Failed API Requests** | 0 (0.00%) |
| **API Requests / sec (RPS)** | **46.78 req/s** |
| **Weighted Average Response Time** | 2.02 ms |
| **Minimum Response Time** | 0.57 ms |
| **Maximum Response Time** | 19.00 ms |
| **Median / P95 / P99 Response Times** | See per-endpoint exact P50/P95/P99 in Section 3 (note: Locust CSV aggregates percentiles per endpoint and overall `Aggregated`, not across arbitrary subsets) |

### B. Full Workload Aggregated (API + Static React SPA Shell)
| Metric | Measured Value |
|---|---|
| **Total Requests** | 3,104 |
| **Successful Requests** | 3,104 |
| **Failed Requests** | 0 (0.00%) |
| **Total Throughput (RPS)** | 52.18 req/s |
| **Average Response Time** | 2.26 ms |
| **Min / Max Response Time** | 0.57 ms / 19.00 ms |
| **Median (P50) Response Time** | 2 ms |
| **P95 Response Time** | 6 ms |
| **P99 Response Time** | 11 ms |

### C. Backend CPU & Memory Consumption (Measured via `psutil`)
| Resource Metric | Measured Value |
|---|---|
| **Node.js Process CPU % (Single-Core / Raw)** | Avg: 1.85% · Peak: 7.80% |
| **Node.js Process CPU % (Normalized Across Logical Cores)** | Avg: 0.11% · Peak: 0.49% |
| **Node.js Memory RSS** | Start/Min: 65.69 MB · Avg: 69.51 MB · Peak: 70.18 MB |
| **System-Wide CPU / RAM Avg** | CPU: 26.29% · RAM: 88.62% |

---

## 3. Individual Endpoint Breakdown

| Endpoint | Reqs | Success | Failures | RPS | Avg (ms) | Min (ms) | P50 (ms) | P95 (ms) | P99 (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `API: GET /api/auth/config` | 100 | 100 | 0 (0.00%) | 1.68 | 4.26 | 0.91 | 4 | 7 | 19 | 18.86 |
| `API: GET /api/auth/session` | 469 | 469 | 0 (0.00%) | 7.88 | 1.60 | 0.59 | 1 | 2 | 5 | 8.97 |
| `API: GET /api/health` | 442 | 442 | 0 (0.00%) | 7.43 | 1.59 | 0.57 | 1 | 2 | 5 | 8.64 |
| `API: GET /api/ingredients` | 966 | 966 | 0 (0.00%) | 16.24 | 1.89 | 0.72 | 2 | 3 | 6 | 12.42 |
| `API: GET /api/stock` | 706 | 706 | 0 (0.00%) | 11.87 | 1.80 | 0.66 | 2 | 2 | 6 | 8.36 |
| `API: POST /api/auth/login (on_start)` | 100 | 100 | 0 (0.00%) | 1.68 | 6.51 | 1.51 | 6 | 17 | 19 | 19.00 |
| `Static: React App Shell (/)` | 321 | 321 | 0 (0.00%) | 5.40 | 4.30 | 0.99 | 2 | 11 | 15 | 16.24 |

---

## 4. Visual Performance Graphs

![Requests Per Second Over Time](rps_over_time.png)

![Response Time Percentiles Over Time](response_times_over_time.png)

![Per-Endpoint Latency Breakdown](endpoint_latency_breakdown.png)

![Node.js CPU and RAM Usage](resource_usage.png)

---

## 5. Identified Bottlenecks & Potential Performance Issues

1. **Synchronous Disk I/O on Hot Read Endpoints (`fs.readFileSync`):**
   - Both `GET /api/ingredients` and `GET /api/stock` execute `JSON.parse(fs.readFileSync(...))` synchronously on every incoming HTTP request. While fast at 18 KB / 1.1 KB under ~50 RPS, this blocks the single-threaded Node.js event loop and will degrade tail latency (`P95`/`P99`) as dataset size grows (e.g., after large CSV merges in `Datasets`).
2. **No HTTP Response Compression or ETag Caching:**
   - Express serves `/api/ingredients` (~18 KB JSON) and static SPA bundles without `gzip`/`brotli` compression or `Cache-Control` / `ETag` revalidation headers.
3. **Unbounded In-Memory Session Store:**
   - `sessions = new Map()` in `server/index.js` stores sessions indefinitely in RAM with no TTL expiration or cleanup interval, which would gradually leak memory in long-running deployments.
4. **Single-Process Execution:**
   - Running `node server/index.js` uses one event loop on one core; heavy concurrent writes (`POST /api/ingredients/merge` or `POST /api/stock/usage`) also perform synchronous `fs.writeFileSync`.

---

## 6. Optimization Recommendations

1. **In-Memory Caching + Invalidation on Write:** Cache parsed `ingredients` and `stock` objects in memory after startup and refresh only on `POST /api/ingredients/merge` or stock mutations, using async `fs.promises.writeFile`.
2. **Add `compression` Middleware & Static Caching:** Enable gzip/brotli compression for API JSON and static JS/CSS assets (`maxAge: '1y'` for hashed Vite assets).
3. **Session Expiration / Persistent Store:** Add a sliding TTL (e.g., 24h) and periodic eviction on `sessions`, or use a persistent store when scaling horizontally.
4. **Input / Rate Guards & Clustering:** Run behind a process manager (e.g., PM2 cluster mode) or reverse proxy (Nginx) if concurrency scales well beyond 100 users.

---

## 7. Overall Assessment: Can LabMetrica Comfortably Handle 100 Concurrent Users?

**Yes — comfortably.** Under 100 concurrent virtual users with realistic pacing (`1–3 s` think time), the converted React + Node.js application sustained **46.78 API RPS** (52.18 total RPS) with **0 failures (0.00%)**, median latency of **2 ms**, P95 of **6 ms**, and lightweight Node.js resource usage (avg **69.5 MB RSS**, peak **0.49%** normalized CPU). Note that this baseline measured read-heavy browsing and session auth; write-heavy bursts (large CSV merges) are infrequent admin operations and remain an estimated scaling risk until in-memory caching and async file writes are added.
