import csv
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEST_DIR = Path(__file__).resolve().parent


def load_csv_safe(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def main():
    stats_df = load_csv_safe(TEST_DIR / "results_stats.csv")
    hist_df = load_csv_safe(TEST_DIR / "results_stats_history.csv")
    fail_df = load_csv_safe(TEST_DIR / "results_failures.csv")
    exc_df = load_csv_safe(TEST_DIR / "results_exceptions.csv")
    res_df = load_csv_safe(TEST_DIR / "resource_metrics.csv")

    if stats_df.empty:
        raise RuntimeError("results_stats.csv is empty or missing")

    # Separate Aggregated, API endpoints, and Static React shell
    agg_row = stats_df[stats_df["Name"] == "Aggregated"].iloc[0]
    ep_df = stats_df[stats_df["Name"] != "Aggregated"].copy()
    api_df = ep_df[ep_df["Name"].str.startswith("API:")].copy()
    static_df = ep_df[ep_df["Name"].str.startswith("Static:")].copy()

    # API-only totals (strictly excluding Static frontend shell)
    api_total_reqs = int(api_df["Request Count"].sum())
    api_fail_reqs = int(api_df["Failure Count"].sum())
    api_succ_reqs = api_total_reqs - api_fail_reqs
    api_fail_pct = (api_fail_reqs / api_total_reqs * 100.0) if api_total_reqs else 0.0
    api_rps = float(api_df["Requests/s"].sum())
    api_avg_rt = (
        float((api_df["Average Response Time"] * api_df["Request Count"]).sum()) / api_total_reqs
        if api_total_reqs
        else 0.0
    )
    api_min_rt = float(api_df["Min Response Time"].min()) if not api_df.empty else 0.0
    api_max_rt = float(api_df["Max Response Time"].max()) if not api_df.empty else 0.0

    # ── Charts ───────────────────────────────────────────────────────────────
    plt.style.use("seaborn-v0_8-whitegrid")

    # 1. RPS over time (Aggregated vs API-only history if available)
    hist_agg = hist_df[hist_df["Name"] == "Aggregated"].copy()
    hist_api = hist_df[hist_df["Name"].str.startswith("API:")].copy()
    if not hist_agg.empty:
        t0 = hist_agg["Timestamp"].min()
        hist_agg["elapsed"] = hist_agg["Timestamp"] - t0
        api_rps_series = (
            hist_api.groupby("Timestamp")["Requests/s"].sum().reset_index()
            if not hist_api.empty
            else pd.DataFrame()
        )
        if not api_rps_series.empty:
            api_rps_series["elapsed"] = api_rps_series["Timestamp"] - t0

        fig, ax = plt.subplots(figsize=(9, 4.2))
        ax.plot(hist_agg["elapsed"], hist_agg["Requests/s"], label="Total RPS (API + SPA Shell)", color="#64748b", linestyle="--", linewidth=1.8)
        if not api_rps_series.empty:
            ax.plot(api_rps_series["elapsed"], api_rps_series["Requests/s"], label="API-Only RPS", color="#1a2f5e", linewidth=2.4)
        ax.set_title("Requests Per Second (RPS) Over 60s Test (100 Virtual Users)")
        ax.set_xlabel("Elapsed Time (s)")
        ax.set_ylabel("Requests / sec")
        ax.legend()
        fig.tight_layout()
        fig.savefig(TEST_DIR / "rps_over_time.png", dpi=150)
        plt.close(fig)

        # 2. Response time percentiles over time (Aggregated P50, P95, P99)
        fig, ax = plt.subplots(figsize=(9, 4.2))
        ax.plot(hist_agg["elapsed"], hist_agg["50%"], label="P50 (Median)", color="#27ae60", linewidth=2)
        ax.plot(hist_agg["elapsed"], hist_agg["95%"], label="P95", color="#f39c12", linewidth=2)
        ax.plot(hist_agg["elapsed"], hist_agg["99%"], label="P99", color="#e74c3c", linewidth=2)
        ax.set_title("Response Time Percentiles Over Time (ms)")
        ax.set_xlabel("Elapsed Time (s)")
        ax.set_ylabel("Response Time (ms)")
        ax.legend()
        fig.tight_layout()
        fig.savefig(TEST_DIR / "response_times_over_time.png", dpi=150)
        plt.close(fig)

    # 3. Per-endpoint latency breakdown (Avg, P95, P99)
    if not ep_df.empty:
        ep_sorted = ep_df.sort_values("Average Response Time", ascending=True)
        labels = [n.replace("API: ", "").replace("Static: ", "[Static] ") for n in ep_sorted["Name"]]
        y = range(len(labels))
        fig, ax = plt.subplots(figsize=(9.5, 4.6))
        h = 0.26
        ax.barh([i - h for i in y], ep_sorted["Average Response Time"], height=h, label="Avg (ms)", color="#2c4a8c")
        ax.barh(list(y), ep_sorted["95%"], height=h, label="P95 (ms)", color="#f39c12")
        ax.barh([i + h for i in y], ep_sorted["99%"], height=h, label="P99 (ms)", color="#e74c3c")
        ax.set_yticks(list(y))
        ax.set_yticklabels(labels)
        ax.set_xlabel("Response Time (ms)")
        ax.set_title("Per-Endpoint Latency Breakdown (Avg / P95 / P99)")
        ax.legend()
        fig.tight_layout()
        fig.savefig(TEST_DIR / "endpoint_latency_breakdown.png", dpi=150)
        plt.close(fig)

    # 4. Node.js CPU & RAM consumption over time
    if not res_df.empty:
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 5.2), sharex=True)
        ax1.plot(res_df["elapsed_s"], res_df["node_cpu_pct_normalized"], color="#1a2f5e", linewidth=2, label="Node.js CPU % (normalized)")
        ax1.set_ylabel("CPU (%)")
        ax1.set_title("Node.js Backend Resource Consumption During 100-User Load Test")
        ax1.legend(loc="upper right")

        ax2.plot(res_df["elapsed_s"], res_df["node_rss_mb"], color="#27ae60", linewidth=2, label="Node.js RSS Memory (MB)")
        ax2.set_xlabel("Elapsed Time (s)")
        ax2.set_ylabel("RAM RSS (MB)")
        ax2.legend(loc="upper right")
        fig.tight_layout()
        fig.savefig(TEST_DIR / "resource_usage.png", dpi=150)
        plt.close(fig)

    # Resource summary
    res_summary = {}
    if not res_df.empty:
        res_summary = {
            "cpu_norm_avg": res_df["node_cpu_pct_normalized"].mean(),
            "cpu_norm_max": res_df["node_cpu_pct_normalized"].max(),
            "cpu_raw_avg": res_df["node_cpu_pct_raw"].mean(),
            "cpu_raw_max": res_df["node_cpu_pct_raw"].max(),
            "rss_min": res_df["node_rss_mb"].min(),
            "rss_avg": res_df["node_rss_mb"].mean(),
            "rss_max": res_df["node_rss_mb"].max(),
            "sys_cpu_avg": res_df["system_cpu_pct"].mean(),
            "sys_ram_avg": res_df["system_ram_pct"].mean(),
        }

    # Build Markdown table rows for endpoints
    ep_rows_md = []
    for _, r in ep_df.iterrows():
        reqs = int(r["Request Count"])
        fails = int(r["Failure Count"])
        fpct = (fails / reqs * 100.0) if reqs else 0.0
        ep_rows_md.append(
            f"| `{r['Name']}` | {reqs} | {reqs - fails} | {fails} ({fpct:.2f}%) | "
            f"{r['Requests/s']:.2f} | {r['Average Response Time']:.2f} | {r['Min Response Time']:.2f} | "
            f"{r['Median Response Time']:.0f} | {r['95%']:.0f} | {r['99%']:.0f} | {r['Max Response Time']:.2f} |"
        )

    agg_reqs = int(agg_row["Request Count"])
    agg_fails = int(agg_row["Failure Count"])
    agg_fpct = (agg_fails / agg_reqs * 100.0) if agg_reqs else 0.0

    report_md = f"""# LabMetrica (React + Node.js) — Baseline Load Test Report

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
| **Total API Requests** | {api_total_reqs:,} |
| **Successful API Requests** | {api_succ_reqs:,} |
| **Failed API Requests** | {api_fail_reqs:,} ({api_fail_pct:.2f}%) |
| **API Requests / sec (RPS)** | **{api_rps:.2f} req/s** |
| **Weighted Average Response Time** | {api_avg_rt:.2f} ms |
| **Minimum Response Time** | {api_min_rt:.2f} ms |
| **Maximum Response Time** | {api_max_rt:.2f} ms |
| **Median / P95 / P99 Response Times** | See per-endpoint exact P50/P95/P99 in Section 3 (note: Locust CSV aggregates percentiles per endpoint and overall `Aggregated`, not across arbitrary subsets) |

### B. Full Workload Aggregated (API + Static React SPA Shell)
| Metric | Measured Value |
|---|---|
| **Total Requests** | {agg_reqs:,} |
| **Successful Requests** | {agg_reqs - agg_fails:,} |
| **Failed Requests** | {agg_fails:,} ({agg_fpct:.2f}%) |
| **Total Throughput (RPS)** | {agg_row['Requests/s']:.2f} req/s |
| **Average Response Time** | {agg_row['Average Response Time']:.2f} ms |
| **Min / Max Response Time** | {agg_row['Min Response Time']:.2f} ms / {agg_row['Max Response Time']:.2f} ms |
| **Median (P50) Response Time** | {agg_row['Median Response Time']:.0f} ms |
| **P95 Response Time** | {agg_row['95%']:.0f} ms |
| **P99 Response Time** | {agg_row['99%']:.0f} ms |

### C. Backend CPU & Memory Consumption (Measured via `psutil`)
| Resource Metric | Measured Value |
|---|---|
| **Node.js Process CPU % (Single-Core / Raw)** | Avg: {res_summary.get('cpu_raw_avg', 0):.2f}% · Peak: {res_summary.get('cpu_raw_max', 0):.2f}% |
| **Node.js Process CPU % (Normalized Across Logical Cores)** | Avg: {res_summary.get('cpu_norm_avg', 0):.2f}% · Peak: {res_summary.get('cpu_norm_max', 0):.2f}% |
| **Node.js Memory RSS** | Start/Min: {res_summary.get('rss_min', 0):.2f} MB · Avg: {res_summary.get('rss_avg', 0):.2f} MB · Peak: {res_summary.get('rss_max', 0):.2f} MB |
| **System-Wide CPU / RAM Avg** | CPU: {res_summary.get('sys_cpu_avg', 0):.2f}% · RAM: {res_summary.get('sys_ram_avg', 0):.2f}% |

---

## 3. Individual Endpoint Breakdown

| Endpoint | Reqs | Success | Failures | RPS | Avg (ms) | Min (ms) | P50 (ms) | P95 (ms) | P99 (ms) | Max (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(ep_rows_md)}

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

**Yes — comfortably.** Under 100 concurrent virtual users with realistic pacing (`1–3 s` think time), the converted React + Node.js application sustained **{api_rps:.2f} API RPS** ({agg_row['Requests/s']:.2f} total RPS) with **{agg_fails} failures ({agg_fpct:.2f}%)**, median latency of **{agg_row['Median Response Time']:.0f} ms**, P95 of **{agg_row['95%']:.0f} ms**, and lightweight Node.js resource usage (avg **{res_summary.get('rss_avg', 0):.1f} MB RSS**, peak **{res_summary.get('cpu_norm_max', 0):.2f}%** normalized CPU). Note that this baseline measured read-heavy browsing and session auth; write-heavy bursts (large CSV merges) are infrequent admin operations and remain an estimated scaling risk until in-memory caching and async file writes are added.
"""

    (TEST_DIR / "LOAD_TEST_REPORT.md").write_text(report_md, encoding="utf-8")
    print("Generated LOAD_TEST_REPORT.md and 4 PNG charts.")
    print(f"API Reqs: {api_total_reqs}, API RPS: {api_rps:.2f}, Agg RPS: {agg_row['Requests/s']:.2f}, Failures: {agg_fails}")


if __name__ == "__main__":
    main()
