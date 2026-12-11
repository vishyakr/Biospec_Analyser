# LabMetrica (React + Node.js) — Staged Stress Test Report

## 1. Test Configuration & Environment Limitations
- **Target Application:** Isolated production Node.js Express server (`labmetrica-react/server/index.js`) serving the compiled React SPA (`dist/`) and `/api/*` endpoints on `http://127.0.0.1:64491`.
- **Workload & Auth Parity:** Identical `locustfile.py` (`HttpUser`, `wait_time = between(1, 3)` s, one-time `POST /api/auth/login` in `on_start` alternating between allowlisted test accounts, read-only tasks across `/api/ingredients`, `/api/stock`, `/api/auth/session`, `/api/health`, and `GET /` separated as `Static:`).
- **Executed Stages:** Up to 100, 200, 300, 500, and 1,000 VUs, each held for **2 minutes (120 s)** after a controlled ramp-up (`10/s`, `20/s`, `25/s`, `25/s`, `50/s`), with a 5 s cooldown between stages.
- **Data Protection:** SHA-256 checksums of `ingredients.csv`, `ingredients.json`, and `stock.json` verified identical before and after testing (`integrity_ok = True`).
- **Local Test Limitation:** Both the Locust load generator and the Node.js Express server executed on the same Windows host (`127.0.0.1`, 16 logical cores). At high user counts (500–1,000 VUs), Locust's Python/gevent worker competes with Node.js for CPU, memory, and loopback TCP stack scheduling, so client-side latency at peak stages includes local generator overhead.

---

## 2. Stage-by-Stage Measured Results

| VUs | Status | Total Reqs | API Reqs | Total RPS | API RPS | Avg (ms) | P50 (ms) | P95 (ms) | P99 (ms) | Max (ms) | Failures | Node CPU Raw (Avg/Peak) | Node RSS (Avg/Peak) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| 100 | completed | 6,576 | 5,927 | 50.90 | **45.88** | 2.11 | 2 | 4 | 10 | 108.18 | 0 (0.00%) | 2.6% / 15.6% | 69.3 / 70.6 MB |
| 200 | completed | 13,133 | 11,830 | 101.74 | **91.65** | 2.47 | 2 | 7 | 17 | 118.32 | 0 (0.00%) | 4.6% / 40.6% | 64.2 / 68.7 MB |
| 300 | completed | 19,864 | 17,935 | 151.64 | **136.92** | 3.92 | 2 | 16 | 35 | 135.77 | 0 (0.00%) | 6.1% / 34.4% | 68.6 / 70.5 MB |
| 500 | completed | 34,034 | 30,908 | 244.47 | **222.01** | 4.67 | 3 | 18 | 38 | 156.80 | 0 (0.00%) | 9.4% / 28.1% | 74.0 / 79.8 MB |
| 1000 | completed | 68,065 | 61,558 | 489.06 | **442.31** | 4.87 | 3 | 18 | 49 | 179.85 | 0 (0.00%) | 12.1% / 46.8% | 84.2 / 99.9 MB |

---

## 3. Baseline (100 VUs, 1 min) vs. Stress Stage 1 (100 VUs, 2 min Hold) & Peak Stage

| Metric | Baseline (100 VUs, 60s) | Stress 100 VUs (130s) | Peak Sustainable Stage (1000 VUs) |
|---|---:|---:|---:|
| **API Requests** | 2,783 | 5,927 | 61,558 |
| **API RPS** | 46.78 | 45.88 | **442.31** |
| **Total RPS (incl. SPA Shell)** | 52.18 | 50.90 | 489.06 |
| **Median (P50) / P95 / P99** | 2 / 6 / 11 ms | 2 / 4 / 10 ms | 3 / 18 / 49 ms |
| **Failure %** | 0.00% | 0.00% | 0.00% |
| **Node.js Avg CPU Raw / RSS** | 1.85% / 69.51 MB | 2.58% / 69.28 MB | 12.14% / 84.24 MB |

---

## 4. Visual Scaling Graphs

![Throughput Scaling](stress_rps_scaling.png)

![Response Time Scaling](stress_latency_scaling.png)

![Failure Rate Scaling](stress_failures_and_errors.png)

![Resource Consumption Scaling](stress_resource_scaling.png)

---

## 5. Errors, Timeouts, Crashes & Connection Failures
No HTTP failures, timeouts, or Locust exceptions occurred in any stage.

---

## 6. Key Threshold Findings & Bottleneck Analysis

- **Maximum stable virtual-user count:** **1000 virtual users** (completed full 2-minute hold with <= 1% failure rate, P95 <= 800 ms, and post-stage health check passing).
- **Maximum sustainable API requests per second:** **442.31 API req/s** (observed at **1000 VUs**; total throughput **489.06 req/s**).
- **Point where P95 latency exceeds 800 ms:** **Not exceeded** in any executed stage (highest measured P95 was **18 ms** at 500 VUs).
- **Point where failure rate exceeds 1%:** **Not exceeded** in any executed stage (highest measured failure rate was **0.00%**).
- **Primary performance bottleneck:**
  - Single-threaded synchronous JSON file reads (`JSON.parse(fs.readFileSync(...))` in `GET /api/ingredients` and `GET /api/stock`) combined with single-core Node.js event loop saturation and local loopback/generator CPU contention at high VU counts. As concurrency climbs from 100 to 1,000 VUs, single-core Node.js CPU utilization rises along with queue wait times (reflected in `P95`/`P99` growth) and unbounded `sessions` Map entries accumulate across logins.

### Recommended Optimizations
1. **In-memory cache for `/api/ingredients` and `/api/stock`** (invalidated only on writes) + async `fs.promises.writeFile`.
2. **HTTP `compression` (gzip/brotli)** and **`ETag`/`Cache-Control`** headers to reduce per-request payload serialization/transfer overhead (~11.9 KB per `/api/ingredients` response).
3. **Session TTL eviction** on the `sessions` Map (or Redis/SQLite store) so memory does not grow monotonically across thousands of logins.
4. **Multi-core clustering** (PM2 / Node `cluster`) behind a reverse proxy for production workloads above 500 concurrent users.
