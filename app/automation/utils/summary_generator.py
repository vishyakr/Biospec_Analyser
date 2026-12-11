import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.settings import TEST_RESULTS_DIR, SCREENSHOTS_DIR, LOGS_DIR  # noqa: E402


def generate_step_summary(results_path: Path, diag_path: Path) -> str:
    data = json.loads(results_path.read_text(encoding="utf-8"))
    diag = json.loads(diag_path.read_text(encoding="utf-8")) if diag_path.exists() else {}
    meta = data["metadata"]
    pipe = data["pipeline"]
    m = data["metrics"]

    mod_stats = data.get("module_stats", {})
    failed_mods = [
        (mod, st["failed"], round((st["failed"] / st["executed"]) * 100, 1))
        for mod, st in mod_stats.items()
        if st.get("failed", 0) > 0 and st.get("executed", 0) > 0
    ]
    failed_mods.sort(key=lambda x: x[1], reverse=True)

    passing_mods = [
        (mod, st["executed"], st["passed"], round((st["passed"] / st["executed"]) * 100, 1))
        for mod, st in mod_stats.items()
        if st.get("executed", 0) > 0 and st.get("passed", 0) > 0
    ]
    passing_mods.sort(key=lambda x: (-x[3], -x[2]))

    failed_cases = [c for c in data["cases"] if c["status"] == "FAILED"][:25]

    expected_artifacts = [
        ("Automation_Test_Report.xlsx", TEST_RESULTS_DIR / "Excel" / "Automation_Test_Report.xlsx"),
        ("Failed_Test_Cases.xlsx", TEST_RESULTS_DIR / "Excel" / "Failed_Test_Cases.xlsx"),
        ("Passed_Test_Cases.xlsx", TEST_RESULTS_DIR / "Excel" / "Passed_Test_Cases.xlsx"),
        ("Summary_Report.xlsx", TEST_RESULTS_DIR / "Excel" / "Summary_Report.xlsx"),
        ("execution-report.html", TEST_RESULTS_DIR / "HTML" / "execution-report.html"),
        ("dashboard.html", TEST_RESULTS_DIR / "HTML" / "dashboard.html"),
        ("Screenshots/", TEST_RESULTS_DIR / "Screenshots"),
        ("Logs/", TEST_RESULTS_DIR / "Logs"),
        ("execution-results.json", TEST_RESULTS_DIR / "JSON" / "execution-results.json"),
        ("summary.md", TEST_RESULTS_DIR / "Summary" / "summary.md"),
    ]
    artifact_lines = [
        f"- **{label}:** {'Generated' if p.exists() else 'Missing'}"
        for label, p in expected_artifacts
    ]

    lines = [
        "# Live GitHub Pages E2E Execution Summary",
        "",
        "## Deployment Information",
        f"- **Deployment URL:** {meta.get('base_url') or 'Not configured'}",
        f"- **Backend API URL:** {meta.get('api_base_url') or 'Not configured (static-only mode)'}",
        f"- **Execution Date:** {meta.get('timestamp')}",
        f"- **Commit SHA:** {meta.get('commit_sha')}",
        f"- **Branch:** {meta.get('branch')}",
        f"- **Workflow Run ID:** {meta.get('execution_id')}",
        "",
        "## Pipeline Status",
        f"- **Build Status:** {pipe.get('build_status')}",
        f"- **Static Analysis Status:** {pipe.get('static_status')}",
        f"- **Deployment Status:** {pipe.get('deploy_status')}",
        f"- **Deployment Verification:** {pipe.get('verify_status')}",
        f"- **Selenium Status:** {pipe.get('selenium_status')}",
        "",
        "## Test Execution",
        f"- **Total Registered Test Cases:** {m['total_registered']}",
        f"- **Executed:** {m['executed']}",
        f"- **Passed:** {m['passed']}",
        f"- **Failed:** {m['failed']}",
        f"- **Skipped:** {m['skipped']}",
        f"- **Blocked:** {m['blocked']}",
        f"- **Not Applicable:** {m['not_applicable']}",
        f"- **Pass Percentage:** {m['pass_percentage']}%",
        f"- **Failure Percentage:** {m['failure_percentage']}%",
        f"- **Execution Duration:** {m['total_duration_sec']}s",
        "",
        "## Top Failed Modules",
    ]
    if failed_mods:
        for mod, cnt, rate in failed_mods[:5]:
            lines.append(f"- **{mod}:** {cnt} failed ({rate}% failure rate)")
    else:
        lines.append("- None")

    lines += ["", "## Failed Tests"]
    if failed_cases:
        for fc in failed_cases:
            lines.append(
                f"- `{fc['test_id']}` — **{fc['test_name']}** ({fc['priority']}): {fc.get('failure_reason', '')}"
            )
    else:
        lines.append("- None")

    lines += ["", "## Top Passing Modules"]
    if passing_mods:
        for mod, ex, pa, rate in passing_mods[:5]:
            lines.append(f"- **{mod}:** {pa}/{ex} passed ({rate}%)")
    else:
        lines.append("- No executed tests recorded")

    lines += [
        "",
        "## Deployment Diagnostics",
        f"- **HTTP Status:** {diag.get('http_status', 'N/A')}",
        f"- **Response Time:** {diag.get('response_time_ms', 'N/A')} ms",
        f"- **JS Assets Loaded:** {len(diag.get('js_assets', []))}",
        f"- **CSS Assets Loaded:** {len(diag.get('css_assets', []))}",
        f"- **Asset Failures:** {len(diag.get('asset_failures', []))}",
        f"- **React Rendered:** {diag.get('react_rendered', 'N/A')}",
        f"- **Backend Reachable:** {diag.get('backend_reachable', 'N/A')}",
        f"- **Errors:** {', '.join(diag.get('errors', [])) or 'None'}",
        "",
        "## Artifacts Generated",
        *artifact_lines,
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results", default="Test Results/JSON/execution-results.json")
    parser.add_argument("--diagnostics", default="Test Results/JSON/deployment-diagnostics.json")
    parser.add_argument("--summary-out", default="")
    args = parser.parse_args()

    md = generate_step_summary(Path(args.results), Path(args.diagnostics))
    if args.summary_out:
        Path(args.summary_out).write_text(md, encoding="utf-8")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
