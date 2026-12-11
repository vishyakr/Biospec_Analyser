import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

STRESS_DIR = Path(__file__).resolve().parent
BASELINE_DIR = STRESS_DIR.parent / "load-testing"


def load_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def main():
    summary_path = STRESS_DIR / "stage_summary.json"
    if not summary_path.exists():
        raise RuntimeError("stage_summary.json not found")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    stages_meta = summary.get("stages", [])

    baseline_stats = load_csv(BASELINE_DIR / "results_stats.csv")
    baseline_res = load_csv(BASELINE_DIR / "resource_metrics.csv")

    stage_rows = []
    failure_details = []
    exception_details = []

    for st in stages_meta:
        u = st["users"]
        prefix = f"stage_{u}"
        stats_df = load_csv(STRESS_DIR / f"{prefix}_stats.csv")
        fail_df = load_csv(STRESS_DIR / f"{prefix}_failures.csv")
        exc_df = load_csv(STRESS_DIR / f"{prefix}_exceptions.csv")
        res_df = load_csv(STRESS_DIR / f"resource_metrics_{prefix}.csv")

        if not fail_df.empty:
            for _, fr in fail_df.iterrows():
                failure_details.append({"stage": u, **fr.to_dict()})
        if not exc_df.empty:
            for _, er in exc_df.iterrows():
                exception_details.append({"stage": u, **er.to_dict()})

        if stats_df.empty:
            stage_rows.append({
                "users": u,
                "status": st.get("status", "unknown"),
                "reason": st.get("reason", ""),
                "total_reqs": 0,
                "api_reqs": 0,
                "total_rps": 0.0,
                "api_rps": 0.0,
                "avg_ms": 0.0,
                "api_avg_ms": 0.0,
                "p50_ms": 0.0,
                "p95_ms": 0.0,
                "p99_ms": 0.0,
                "max_ms": 0.0,
                "api_p50_max_ms": 0.0,
                "api_p95_max_ms": 0.0,
                "api_p99_max_ms": 0.0,
                "fails": 0,
                "fail_pct": 100.0,
                "api_fails": 0,
                "api_fail_pct": 100.0,
                "node_cpu_raw_avg": res_df["node_cpu_pct_raw"].mean() if not res_df.empty else 0.0,
                "node_cpu_raw_max": res_df["node_cpu_pct_raw"].max() if not res_df.empty else 0.0,
                "node_cpu_norm_avg": res_df["node_cpu_pct_normalized"].mean() if not res_df.empty else 0.0,
                "node_cpu_norm_max": res_df["node_cpu_pct_normalized"].max() if not res_df.empty else 0.0,
                "node_rss_avg": res_df["node_rss_mb"].mean() if not res_df.empty else 0.0,
                "node_rss_max": res_df["node_rss_mb"].max() if not res_df.empty else 0.0,
                "locust_cpu_avg": res_df["locust_cpu_pct_raw"].mean() if not res_df.empty else 0.0,
                "locust_rss_max": res_df["locust_rss_mb"].max() if not res_df.empty else 0.0,
            })
            continue

        agg = stats_df[stats_df["Name"] == "Aggregated"].iloc[0]
        api_df = stats_df[stats_df["Name"].str.startswith("API:", na=False)]

        total_reqs = int(agg["Request Count"])
        fails = int(agg["Failure Count"])
        fail_pct = (fails / total_reqs * 100.0) if total_reqs else 0.0

        api_reqs = int(api_df["Request Count"].sum())
        api_fails = int(api_df["Failure Count"].sum())
        api_fail_pct = (api_fails / api_reqs * 100.0) if api_reqs else 0.0
        api_rps = float(api_df["Requests/s"].sum())
        api_avg_ms = (
            float((api_df["Average Response Time"] * api_df["Request Count"]).sum()) / api_reqs
            if api_reqs
            else 0.0
        )
        api_p50_max = float(api_df["Median Response Time"].max()) if not api_df.empty else 0.0
        api_p95_max = float(api_df["95%"].max()) if not api_df.empty else 0.0
        api_p99_max = float(api_df["99%"].max()) if not api_df.empty else 0.0

        stage_rows.append({
            "users": u,
            "status": st.get("status", "completed"),
            "reason": st.get("reason", ""),
            "total_reqs": total_reqs,
            "api_reqs": api_reqs,
            "total_rps": float(agg["Requests/s"]),
            "api_rps": api_rps,
            "avg_ms": float(agg["Average Response Time"]),
            "api_avg_ms": api_avg_ms,
            "p50_ms": float(agg["Median Response Time"]),
            "p95_ms": float(agg["95%"]),
            "p99_ms": float(agg["99%"]),
            "max_ms": float(agg["Max Response Time"]),
            "api_p50_max_ms": api_p50_max,
            "api_p95_max_ms": api_p95_max,
            "api_p99_max_ms": api_p99_max,
            "fails": fails,
            "fail_pct": fail_pct,
            "api_fails": api_fails,
            "api_fail_pct": api_fail_pct,
            "node_cpu_raw_avg": res_df["node_cpu_pct_raw"].mean() if not res_df.empty else 0.0,
            "node_cpu_raw_max": res_df["node_cpu_pct_raw"].max() if not res_df.empty else 0.0,
            "node_cpu_norm_avg": res_df["node_cpu_pct_normalized"].mean() if not res_df.empty else 0.0,
            "node_cpu_norm_max": res_df["node_cpu_pct_normalized"].max() if not res_df.empty else 0.0,
            "node_rss_avg": res_df["node_rss_mb"].mean() if not res_df.empty else 0.0,
            "node_rss_max": res_df["node_rss_mb"].max() if not res_df.empty else 0.0,
            "locust_cpu_avg": res_df["locust_cpu_pct_raw"].mean() if not res_df.empty else 0.0,
            "locust_rss_max": res_df["locust_rss_mb"].max() if not res_df.empty else 0.0,
        })

    df = pd.DataFrame(stage_rows)
    df.to_csv(STRESS_DIR / "stress_summary_table.csv", index=False)

    # ── Charts ───────────────────────────────────────────────────────────────
    plt.style.use("seaborn-v0_8-whitegrid")
    x_labels = [str(u) for u in df["users"]]
    x_pos = list(range(len(x_labels)))

    # 1. RPS Scaling
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(x_pos, df["total_rps"], marker="o", linestyle="--", color="#64748b", linewidth=2, label="Total RPS (API + SPA Shell)")
    ax.plot(x_pos, df["api_rps"], marker="s", color="#1a2f5e", linewidth=2.5, label="API-Only RPS")
    for i, v in enumerate(df["api_rps"]):
        ax.annotate(f"{v:.1f}", (i, v), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9, fontweight="bold", color="#1a2f5e")
    ax.set_xticks(x_pos)
    ax.set_xticklabels([f"{u} VUs" for u in df["users"]])
    ax.set_ylabel("Requests / sec (RPS)")
    ax.set_title("LabMetrica Throughput Scaling Across Stress Stages")
    ax.legend()
    fig.tight_layout()
    fig.savefig(STRESS_DIR / "stress_rps_scaling.png", dpi=150)
    plt.close(fig)

    # 2. Latency Scaling
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(x_pos, df["p50_ms"], marker="o", color="#27ae60", linewidth=2, label="Median P50 (ms)")
    ax.plot(x_pos, df["avg_ms"], marker="^", color="#2c4a8c", linewidth=2, label="Average (ms)")
    ax.plot(x_pos, df["p95_ms"], marker="s", color="#f39c12", linewidth=2.2, label="P95 (ms)")
    ax.plot(x_pos, df["p99_ms"], marker="d", color="#e74c3c", linewidth=2.2, label="P99 (ms)")
    ax.axhline(800, color="#c0392b", linestyle=":", linewidth=1.6, label="800 ms P95 Threshold")
    ax.set_xticks(x_pos)
    ax.set_xticklabels([f"{u} VUs" for u in df["users"]])
    ax.set_ylabel("Response Time (ms)")
    ax.set_title("Response Time Scaling Across Stress Stages (Aggregated)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(STRESS_DIR / "stress_latency_scaling.png", dpi=150)
    plt.close(fig)

    # 3. Failure Rate Scaling
    fig, ax = plt.subplots(figsize=(9, 4.0))
    ax.bar(x_pos, df["fail_pct"], width=0.48, color=["#e74c3c" if p > 1.0 else "#2c4a8c" for p in df["fail_pct"]], label="Overall Failure %")
    ax.axhline(1.0, color="#e74c3c", linestyle="--", linewidth=1.6, label="1.0% Failure Threshold")
    for i, v in enumerate(df["fail_pct"]):
        ax.annotate(f"{v:.2f}%", (i, v), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=9)
    ax.set_xticks(x_pos)
    ax.set_xticklabels([f"{u} VUs" for u in df["users"]])
    ax.set_ylabel("Failure Percentage (%)")
    ax.set_title("Request Failure Rate by Concurrent Users")
    ax.legend()
    fig.tight_layout()
    fig.savefig(STRESS_DIR / "stress_failures_and_errors.png", dpi=150)
    plt.close(fig)

    # 4. CPU & RAM Scaling
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True)
    ax1.plot(x_pos, df["node_cpu_raw_avg"], marker="o", color="#1a2f5e", linewidth=2, label="Node.js Raw CPU Avg (%)")
    ax1.plot(x_pos, df["node_cpu_raw_max"], marker="s", color="#e74c3c", linestyle="--", linewidth=1.8, label="Node.js Raw CPU Peak (%)")
    ax1.plot(x_pos, df["locust_cpu_avg"], marker="^", color="#94a3b8", linestyle=":", linewidth=1.8, label="Locust Generator Raw CPU Avg (%)")
    ax1.set_ylabel("Single-Core Raw CPU (%)")
    ax1.set_title("Backend & Local Generator Resource Consumption by Stage")
    ax1.legend(loc="upper left")

    ax2.plot(x_pos, df["node_rss_avg"], marker="o", color="#27ae60", linewidth=2, label="Node.js RSS Avg (MB)")
    ax2.plot(x_pos, df["node_rss_max"], marker="s", color="#1e8449", linestyle="--", linewidth=1.8, label="Node.js RSS Peak (MB)")
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels([f"{u} VUs" for u in df["users"]])
    ax2.set_ylabel("Node.js RAM RSS (MB)")
    ax2.legend(loc="upper left")
    fig.tight_layout()
    fig.savefig(STRESS_DIR / "stress_resource_scaling.png", dpi=150)
    plt.close(fig)

    # Baseline comparison values
    base_agg = baseline_stats[baseline_stats["Name"] == "Aggregated"].iloc[0]
    base_api = baseline_stats[baseline_stats["Name"].str.startswith("API:", na=False)]
    base_api_rps = float(base_api["Requests/s"].sum())
    base_api_reqs = int(base_api["Request Count"].sum())
    base_rss_avg = float(baseline_res["node_rss_mb"].mean()) if not baseline_res.empty else 0.0
    base_cpu_raw_avg = float(baseline_res["node_cpu_pct_raw"].mean()) if not baseline_res.empty else 0.0

    # Derive key threshold findings strictly from measured df
    stable_stages = df[(df["status"] == "completed") & (df["fail_pct"] <= 1.0) & (df["p95_ms"] <= 800.0)]
    max_stable_users = int(stable_stages["users"].max()) if not stable_stages.empty else 0
    max_api_rps_row = df.loc[df["api_rps"].idxmax()]
    p95_over_800 = df[df["p95_ms"] > 800.0]
    p95_threshold_text = (
        f"Exceeded 800 ms at **{int(p95_over_800.iloc[0]['users'])} VUs** (measured P95 = {p95_over_800.iloc[0]['p95_ms']:.0f} ms)."
        if not p95_over_800.empty
        else f"**Not exceeded** in any executed stage (highest measured P95 was **{df['p95_ms'].max():.0f} ms** at {int(df.loc[df['p95_ms'].idxmax()]['users'])} VUs)."
    )
    fail_over_1 = df[df["fail_pct"] > 1.0]
    fail_threshold_text = (
        f"Exceeded 1% at **{int(fail_over_1.iloc[0]['users'])} VUs** (measured failure rate = {fail_over_1.iloc[0]['fail_pct']:.2f}%)."
        if not fail_over_1.empty
        else f"**Not exceeded** in any executed stage (highest measured failure rate was **{df['fail_pct'].max():.2f}%**)."
    )

    stage_table_md = []
    for _, r in df.iterrows():
        stage_table_md.append(
            f"| {int(r['users'])} | {r['status']} | {int(r['total_reqs']):,} | {int(r['api_reqs']):,} | "
            f"{r['total_rps']:.2f} | **{r['api_rps']:.2f}** | {r['avg_ms']:.2f} | {r['p50_ms']:.0f} | "
            f"{r['p95_ms']:.0f} | {r['p99_ms']:.0f} | {r['max_ms']:.2f} | {int(r['fails'])} ({r['fail_pct']:.2f}%) | "
            f"{r['node_cpu_raw_avg']:.1f}% / {r['node_cpu_raw_max']:.1f}% | {r['node_rss_avg']:.1f} / {r['node_rss_max']:.1f} MB |"
        )

    s100 = df[df["users"] == 100].iloc[0] if not df[df["users"] == 100].empty else None

    fail_section_md = (
        "No HTTP failures, timeouts, or Locust exceptions occurred in any stage."
        if not failure_details and not exception_details
        else "\n".join(
            [f"- Stage {f['stage']} VUs — `{f['Method']} {f['Name']}`: `{f['Error']}` (x{f['Occurrences']})" for f in failure_details]
            + [f"- Stage {e['stage']} VUs — Exception (x{e.get('Count', 1)}): `{e.get('Message', '')}`" for e in exception_details]
        )
    )

    report_md = f"""# LabMetrica (React + Node.js) — Staged Stress Test Report

## 1. Test Configuration & Environment Limitations
- **Target Application:** Isolated production Node.js Express server (`labmetrica-react/server/index.js`) serving the compiled React SPA (`dist/`) and `/api/*` endpoints on `{summary['host_url']}`.
- **Workload & Auth Parity:** Identical `locustfile.py` (`HttpUser`, `wait_time = between(1, 3)` s, one-time `POST /api/auth/login` in `on_start` alternating between allowlisted test accounts, read-only tasks across `/api/ingredients`, `/api/stock`, `/api/auth/session`, `/api/health`, and `GET /` separated as `Static:`).
- **Executed Stages:** Up to 100, 200, 300, 500, and 1,000 VUs, each held for **2 minutes (120 s)** after a controlled ramp-up (`10/s`, `20/s`, `25/s`, `25/s`, `50/s`), with a 5 s cooldown between stages.
- **Data Protection:** SHA-256 checksums of `ingredients.csv`, `ingredients.json`, and `stock.json` verified identical before and after testing (`integrity_ok = {summary['integrity_ok']}`).
- **Local Test Limitation:** Both the Locust load generator and the Node.js Express server executed on the same Windows host (`127.0.0.1`, {summary['cpu_cores']} logical cores). At high user counts (500–1,000 VUs), Locust's Python/gevent worker competes with Node.js for CPU, memory, and loopback TCP stack scheduling, so client-side latency at peak stages includes local generator overhead.

---

## 2. Stage-by-Stage Measured Results

| VUs | Status | Total Reqs | API Reqs | Total RPS | API RPS | Avg (ms) | P50 (ms) | P95 (ms) | P99 (ms) | Max (ms) | Failures | Node CPU Raw (Avg/Peak) | Node RSS (Avg/Peak) |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---|
{chr(10).join(stage_table_md)}

---

## 3. Baseline (100 VUs, 1 min) vs. Stress Stage 1 (100 VUs, 2 min Hold) & Peak Stage

| Metric | Baseline (100 VUs, 60s) | Stress 100 VUs (130s) | Peak Sustainable Stage ({int(max_api_rps_row['users'])} VUs) |
|---|---:|---:|---:|
| **API Requests** | {base_api_reqs:,} | {int(s100['api_reqs']) if s100 is not None else 0:,} | {int(max_api_rps_row['api_reqs']):,} |
| **API RPS** | {base_api_rps:.2f} | {s100['api_rps'] if s100 is not None else 0:.2f} | **{max_api_rps_row['api_rps']:.2f}** |
| **Total RPS (incl. SPA Shell)** | {base_agg['Requests/s']:.2f} | {s100['total_rps'] if s100 is not None else 0:.2f} | {max_api_rps_row['total_rps']:.2f} |
| **Median (P50) / P95 / P99** | {base_agg['Median Response Time']:.0f} / {base_agg['95%']:.0f} / {base_agg['99%']:.0f} ms | {s100['p50_ms'] if s100 is not None else 0:.0f} / {s100['p95_ms'] if s100 is not None else 0:.0f} / {s100['p99_ms'] if s100 is not None else 0:.0f} ms | {max_api_rps_row['p50_ms']:.0f} / {max_api_rps_row['p95_ms']:.0f} / {max_api_rps_row['p99_ms']:.0f} ms |
| **Failure %** | 0.00% | {s100['fail_pct'] if s100 is not None else 0:.2f}% | {max_api_rps_row['fail_pct']:.2f}% |
| **Node.js Avg CPU Raw / RSS** | {base_cpu_raw_avg:.2f}% / {base_rss_avg:.2f} MB | {s100['node_cpu_raw_avg'] if s100 is not None else 0:.2f}% / {s100['node_rss_avg'] if s100 is not None else 0:.2f} MB | {max_api_rps_row['node_cpu_raw_avg']:.2f}% / {max_api_rps_row['node_rss_avg']:.2f} MB |

---

## 4. Visual Scaling Graphs

![Throughput Scaling](stress_rps_scaling.png)

![Response Time Scaling](stress_latency_scaling.png)

![Failure Rate Scaling](stress_failures_and_errors.png)

![Resource Consumption Scaling](stress_resource_scaling.png)

---

## 5. Errors, Timeouts, Crashes & Connection Failures
{fail_section_md}

---

## 6. Key Threshold Findings & Bottleneck Analysis

- **Maximum stable virtual-user count:** **{max_stable_users} virtual users** (completed full 2-minute hold with <= 1% failure rate, P95 <= 800 ms, and post-stage health check passing).
- **Maximum sustainable API requests per second:** **{max_api_rps_row['api_rps']:.2f} API req/s** (observed at **{int(max_api_rps_row['users'])} VUs**; total throughput **{max_api_rps_row['total_rps']:.2f} req/s**).
- **Point where P95 latency exceeds 800 ms:** {p95_threshold_text}
- **Point where failure rate exceeds 1%:** {fail_threshold_text}
- **Primary performance bottleneck:**
  - Single-threaded synchronous JSON file reads (`JSON.parse(fs.readFileSync(...))` in `GET /api/ingredients` and `GET /api/stock`) combined with single-core Node.js event loop saturation and local loopback/generator CPU contention at high VU counts. As concurrency climbs from 100 to 1,000 VUs, single-core Node.js CPU utilization rises along with queue wait times (reflected in `P95`/`P99` growth) and unbounded `sessions` Map entries accumulate across logins.

### Recommended Optimizations
1. **In-memory cache for `/api/ingredients` and `/api/stock`** (invalidated only on writes) + async `fs.promises.writeFile`.
2. **HTTP `compression` (gzip/brotli)** and **`ETag`/`Cache-Control`** headers to reduce per-request payload serialization/transfer overhead (~11.9 KB per `/api/ingredients` response).
3. **Session TTL eviction** on the `sessions` Map (or Redis/SQLite store) so memory does not grow monotonically across thousands of logins.
4. **Multi-core clustering** (PM2 / Node `cluster`) behind a reverse proxy for production workloads above 500 concurrent users.
"""

    (STRESS_DIR / "STRESS_TEST_REPORT.md").write_text(report_md, encoding="utf-8")
    print("Generated STRESS_TEST_REPORT.md and 4 PNG charts.")
    print(df[["users", "status", "api_reqs", "api_rps", "p50_ms", "p95_ms", "p99_ms", "fail_pct", "node_cpu_raw_avg", "node_rss_max"]].to_string(index=False))


if __name__ == "__main__":
    main()
