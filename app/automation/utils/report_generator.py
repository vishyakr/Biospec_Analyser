import html
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.settings import DATA_DIR, TEST_RESULTS_DIR, Settings  # noqa: E402


def _collect_worker_records() -> dict[str, dict]:
    """Read per-test JSON lines emitted by pytest workers."""
    raw_dir = TEST_RESULTS_DIR / "JSON" / "workers"
    records: dict[str, dict] = {}
    if not raw_dir.exists():
        return records
    for jf in sorted(raw_dir.glob("*.jsonl")):
        for line in jf.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            item = json.loads(line)
            records[item["test_id"]] = item
    return records


def build_execution_results() -> dict:
    registry_path = DATA_DIR / "test_case_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else []
    diag_path = TEST_RESULTS_DIR / "JSON" / "deployment-diagnostics.json"
    diagnostics = json.loads(diag_path.read_text(encoding="utf-8")) if diag_path.exists() else {}
    worker_records = _collect_worker_records()

    verify_failed = diagnostics.get("status") == "FAILED" or Settings.VERIFY_STATUS == "FAILED"
    merged_cases = []

    for reg in registry:
        tid = reg["test_id"]
        rec = worker_records.get(tid)
        if rec:
            merged_cases.append({**reg, **rec})
        else:
            # Test was registered in registry but not executed (e.g., deployment failed before Selenium)
            status = reg.get("default_status") or ("BLOCKED" if verify_failed else "SKIPPED")
            reason = (
                "Deployment verification failed before Selenium execution."
                if verify_failed
                else reg.get("unsupported_reason", "Not executed in this run.")
            )
            merged_cases.append({
                **reg,
                "status": status,
                "duration_sec": 0.0,
                "actual_result": reason,
                "failure_reason": reason if status == "BLOCKED" else "",
                "error_type": "",
                "screenshots": [],
                "console_logs": [],
            })

    total_registered = len(merged_cases)
    passed = sum(1 for c in merged_cases if c["status"] == "PASSED")
    failed = sum(1 for c in merged_cases if c["status"] == "FAILED")
    skipped = sum(1 for c in merged_cases if c["status"] == "SKIPPED")
    blocked = sum(1 for c in merged_cases if c["status"] == "BLOCKED")
    not_applicable = sum(1 for c in merged_cases if c["status"] == "NOT_APPLICABLE")
    executed = passed + failed

    pass_pct = round((passed / executed) * 100, 2) if executed > 0 else 0.0
    fail_pct = round((failed / executed) * 100, 2) if executed > 0 else 0.0

    critical_exec = [c for c in merged_cases if c.get("priority") == "Critical" and c["status"] in {"PASSED", "FAILED"}]
    critical_fail = [c for c in critical_exec if c["status"] == "FAILED"]
    critical_fail_pct = round((len(critical_fail) / len(critical_exec)) * 100, 2) if critical_exec else 0.0

    durations = [float(c.get("duration_sec", 0.0)) for c in merged_cases if c["status"] in {"PASSED", "FAILED"}]
    total_dur = round(sum(durations), 2)
    avg_dur = round(total_dur / len(durations), 3) if durations else 0.0

    by_module = defaultdict(lambda: {"registered": 0, "executed": 0, "passed": 0, "failed": 0, "blocked": 0, "skipped": 0, "not_applicable": 0})
    by_priority = defaultdict(lambda: {"registered": 0, "executed": 0, "passed": 0, "failed": 0})
    for c in merged_cases:
        m = by_module[c["module"]]
        p = by_priority[c["priority"]]
        m["registered"] += 1
        p["registered"] += 1
        st = c["status"]
        if st in {"PASSED", "FAILED"}:
            m["executed"] += 1
            p["executed"] += 1
        if st == "PASSED":
            m["passed"] += 1
            p["passed"] += 1
        elif st == "FAILED":
            m["failed"] += 1
            p["failed"] += 1
        elif st == "BLOCKED":
            m["blocked"] += 1
        elif st == "SKIPPED":
            m["skipped"] += 1
        elif st == "NOT_APPLICABLE":
            m["not_applicable"] += 1

    return {
        "metadata": {
            "execution_id": Settings.EXECUTION_ID,
            "timestamp": Settings.EXEC_TIMESTAMP or datetime.now(timezone.utc).isoformat(),
            "commit_sha": Settings.COMMIT_SHA,
            "branch": Settings.BRANCH_NAME,
            "base_url": Settings.BASE_URL,
            "api_base_url": Settings.API_BASE_URL,
        },
        "pipeline": {
            "build_status": Settings.BUILD_STATUS,
            "static_status": Settings.STATIC_STATUS,
            "deploy_status": Settings.DEPLOY_STATUS,
            "verify_status": diagnostics.get("status", Settings.VERIFY_STATUS),
            "selenium_status": "BLOCKED" if verify_failed else ("FAILED" if failed > 0 else ("PASSED" if executed > 0 else "BLOCKED")),
        },
        "diagnostics": diagnostics,
        "metrics": {
            "total_registered": total_registered,
            "executed": executed,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "blocked": blocked,
            "not_applicable": not_applicable,
            "pass_percentage": pass_pct,
            "failure_percentage": fail_pct,
            "critical_executed": len(critical_exec),
            "critical_failed": len(critical_fail),
            "critical_failure_percentage": critical_fail_pct,
            "total_duration_sec": total_dur,
            "avg_duration_sec": avg_dur,
        },
        "module_stats": dict(by_module),
        "priority_stats": dict(by_priority),
        "cases": merged_cases,
    }


def _render_trend_svg(history: list[dict]) -> str:
    if not history:
        return "<p>No historical executions recorded yet. Current run establishes the baseline.</p>"
    pts = history[-15:]
    w, h, pad = 700, 220, 36
    iw, ih = w - 2 * pad, h - 2 * pad
    coords = []
    for idx, item in enumerate(pts):
        x = pad + (idx / max(len(pts) - 1, 1)) * iw
        pct = float(item.get("pass_percentage", 0))
        y = pad + ih - (pct / 100.0) * ih
        coords.append((x, y, pct, item.get("execution_id", "")))
    poly = " ".join(f"{x:.1f},{y:.1f}" for x, y, _, _ in coords)
    circles = "".join(
        f"<circle cx='{x:.1f}' cy='{y:.1f}' r='4' fill='#1a2f5e'><title>{html.escape(str(eid))}: {pct}%</title></circle>"
        for x, y, pct, eid in coords
    )
    return (
        f"<svg viewBox='0 0 {w} {h}' style='width:100%;max-width:760px;background:#fff;border:1px solid #e2e8f0;border-radius:8px'>"
        f"<line x1='{pad}' y1='{pad}' x2='{w-pad}' y2='{pad}' stroke='#e2e8f0' stroke-dasharray='4 4'/>"
        f"<line x1='{pad}' y1='{h-pad}' x2='{w-pad}' y2='{h-pad}' stroke='#94a3b8'/>"
        f"<polyline fill='none' stroke='#1a2f5e' stroke-width='2.5' points='{poly}'/>"
        f"{circles}</svg>"
    )


def generate_html_and_markdown(data: dict) -> None:
    html_dir = TEST_RESULTS_DIR / "HTML"
    json_dir = TEST_RESULTS_DIR / "JSON"
    sum_dir = TEST_RESULTS_DIR / "Summary"
    for d in (html_dir, json_dir, sum_dir):
        d.mkdir(parents=True, exist_ok=True)

    (json_dir / "execution-results.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    hist_path = json_dir / "history.json"
    history = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() else []

    m = data["metrics"]
    meta = data["metadata"]
    pipe = data["pipeline"]

    case_rows_html = []
    for c in data["cases"]:
        status = c["status"]
        color = "#1e8449" if status == "PASSED" else "#c0392b" if status == "FAILED" else "#b7791f"
        shots = ", ".join(Path(s).name for s in c.get("screenshots", []))
        logs = html.escape("\n".join(str(x) for x in c.get("console_logs", []))[:400])
        case_rows_html.append(
            f"<tr><td><code>{html.escape(c['test_id'])}</code></td>"
            f"<td>{html.escape(c['module'])}</td>"
            f"<td>{html.escape(c['test_name'])}</td>"
            f"<td>{html.escape(c['priority'])}</td>"
            f"<td style='color:{color};font-weight:700'>{status}</td>"
            f"<td>{c.get('duration_sec', 0)}s</td>"
            f"<td>{html.escape(str(c.get('failure_reason') or c.get('actual_result', '')))}</td>"
            f"<td>{html.escape(shots)}</td>"
            f"<td><pre style='margin:0;white-space:pre-wrap;font-size:11px'>{logs}</pre></td></tr>"
        )

    exec_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>LabMetrica Execution Report</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;background:#f8fafc;color:#0f172a}}
table{{width:100%;border-collapse:collapse;background:#fff;font-size:13px}}
th,td{{border:1px solid #e2e8f0;padding:8px;text-align:left;vertical-align:top}}
th{{background:#1a2f5e;color:#fff;position:sticky;top:0}}</style></head>
<body>
<h1>LabMetrica Live Selenium E2E Execution Report</h1>
<p><strong>Execution ID:</strong> {html.escape(str(meta['execution_id']))} |
<strong>URL:</strong> {html.escape(str(meta['base_url']))} |
<strong>Commit:</strong> {html.escape(str(meta['commit_sha']))}</p>
<p><strong>Registered:</strong> {m['total_registered']} | <strong>Executed:</strong> {m['executed']} |
<strong>Passed:</strong> {m['passed']} | <strong>Failed:</strong> {m['failed']} |
<strong>Blocked:</strong> {m['blocked']} | <strong>Skipped:</strong> {m['skipped']} |
<strong>N/A:</strong> {m['not_applicable']} | <strong>Pass Rate:</strong> {m['pass_percentage']}%</p>
<table><thead><tr><th>Test ID</th><th>Module</th><th>Test Name</th><th>Priority</th><th>Status</th><th>Duration</th><th>Details</th><th>Screenshots</th><th>Browser Logs</th></tr></thead>
<tbody>{''.join(case_rows_html)}</tbody></table></body></html>"""
    (html_dir / "execution-report.html").write_text(exec_html, encoding="utf-8")

    mod_rows = "".join(
        f"<tr><td>{html.escape(mod)}</td><td>{st['registered']}</td><td>{st['executed']}</td>"
        f"<td>{st['passed']}</td><td>{st['failed']}</td><td>{st['blocked']}</td><td>{st['not_applicable']}</td></tr>"
        for mod, st in sorted(data["module_stats"].items())
    )
    prio_rows = "".join(
        f"<tr><td>{html.escape(pr)}</td><td>{st['registered']}</td><td>{st['executed']}</td>"
        f"<td>{st['passed']}</td><td>{st['failed']}</td></tr>"
        for pr, st in data["priority_stats"].items()
    )
    dash_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>LabMetrica Quality Dashboard</title>
<style>body{{font-family:system-ui,sans-serif;margin:24px;background:#f4f7fb;color:#0f172a}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:16px 0}}
.kpi{{background:#fff;border:1px solid #e2e8f0;border-radius:10px;padding:14px}}
table{{width:100%;border-collapse:collapse;background:#fff;margin-bottom:20px}}
th,td{{border:1px solid #e2e8f0;padding:8px;text-align:left}}
th{{background:#1a2f5e;color:#fff}}</style></head>
<body>
<h1>LabMetrica CI/CD Quality Dashboard</h1>
<p>Build: <strong>{pipe['build_status']}</strong> | Static: <strong>{pipe['static_status']}</strong> |
Deploy: <strong>{pipe['deploy_status']}</strong> | Verification: <strong>{pipe['verify_status']}</strong></p>
<div class="kpis">
  <div class="kpi"><div>Registered</div><h2>{m['total_registered']}</h2></div>
  <div class="kpi"><div>Executed</div><h2>{m['executed']}</h2></div>
  <div class="kpi"><div>Passed</div><h2 style="color:#1e8449">{m['passed']}</h2></div>
  <div class="kpi"><div>Failed</div><h2 style="color:#c0392b">{m['failed']}</h2></div>
  <div class="kpi"><div>Blocked / N/A</div><h2>{m['blocked']} / {m['not_applicable']}</h2></div>
  <div class="kpi"><div>Executed Pass %</div><h2>{m['pass_percentage']}%</h2></div>
</div>
<h2>Historical Execution Pass Rate Trend (Historical Runs: {len(history)})</h2>
{_render_trend_svg(history)}
<h2>Module Statistics</h2>
<table><thead><tr><th>Module</th><th>Registered</th><th>Executed</th><th>Passed</th><th>Failed</th><th>Blocked</th><th>N/A</th></tr></thead><tbody>{mod_rows}</tbody></table>
<h2>Priority Statistics</h2>
<table><thead><tr><th>Priority</th><th>Registered</th><th>Executed</th><th>Passed</th><th>Failed</th></tr></thead><tbody>{prio_rows}</tbody></table>
</body></html>"""
    (html_dir / "dashboard.html").write_text(dash_html, encoding="utf-8")

    summary_md = (
        f"# LabMetrica E2E Summary ({meta['execution_id']})\n\n"
        f"- **URL:** {meta['base_url']}\n"
        f"- **Registered:** {m['total_registered']} | **Executed:** {m['executed']}\n"
        f"- **Passed:** {m['passed']} | **Failed:** {m['failed']} | **Blocked:** {m['blocked']} | **N/A:** {m['not_applicable']}\n"
        f"- **Executed Pass Rate:** {m['pass_percentage']}%\n"
    )
    (sum_dir / "summary.md").write_text(summary_md, encoding="utf-8")


if __name__ == "__main__":
    res = build_execution_results()
    generate_html_and_markdown(res)
    print("Generated HTML, JSON, and Markdown reports.")
