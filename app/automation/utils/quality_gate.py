import argparse
import json
import sys
from pathlib import Path


def evaluate_quality_gate(results: dict, verify_outcome: str) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    pipe = results.get("pipeline", {})
    m = results.get("metrics", {})

    if pipe.get("build_status") == "FAILED":
        reasons.append("Production build failed.")
    if pipe.get("deploy_status") == "FAILED":
        reasons.append("GitHub Pages deployment failed.")
    if verify_outcome != "success" or pipe.get("verify_status") != "PASSED":
        reasons.append("Live deployment verification failed.")

    executed = int(m.get("executed", 0))
    if executed <= 0:
        reasons.append("Zero tests were executed (invalid E2E run).")

    crit_fail_pct = float(m.get("critical_failure_percentage", 0.0))
    if crit_fail_pct > 5.0:
        reasons.append(f"Critical failure rate {crit_fail_pct}% exceeds 5.0% threshold.")

    pass_pct = float(m.get("pass_percentage", 0.0))
    if executed > 0 and pass_pct < 95.0:
        reasons.append(f"Overall pass percentage {pass_pct}% is below 95.0% threshold.")

    return len(reasons) == 0, reasons


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate CI/CD E2E quality gate")
    parser.add_argument("--results", default="Test Results/JSON/execution-results.json")
    parser.add_argument("--verify-outcome", default="success")
    args = parser.parse_args()

    data = json.loads(Path(args.results).read_text(encoding="utf-8"))
    passed, reasons = evaluate_quality_gate(data, args.verify_outcome)
    print(json.dumps({"quality_gate_passed": passed, "reasons": reasons}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
