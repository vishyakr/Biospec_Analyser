import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path


def run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


def fetch_history(branch: str, out_file: Path, repo_root: Path) -> list[dict]:
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fetch_res = run_git(["fetch", "origin", branch], repo_root)
    if fetch_res.returncode == 0:
        show_res = run_git(["show", f"origin/{branch}:history.json"], repo_root)
        if show_res.returncode == 0 and show_res.stdout.strip():
            data = json.loads(show_res.stdout)
            out_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
            return data
    if out_file.exists():
        return json.loads(out_file.read_text(encoding="utf-8"))
    out_file.write_text("[]", encoding="utf-8")
    return []


def build_history_entry(results: dict) -> dict:
    meta = results["metadata"]
    pipe = results["pipeline"]
    m = results["metrics"]
    return {
        "execution_id": meta.get("execution_id"),
        "timestamp": meta.get("timestamp"),
        "commit_sha": meta.get("commit_sha"),
        "branch": meta.get("branch"),
        "build_status": pipe.get("build_status"),
        "deploy_status": pipe.get("deploy_status"),
        "total_tests": m.get("total_registered"),
        "executed": m.get("executed"),
        "passed": m.get("passed"),
        "failed": m.get("failed"),
        "skipped": m.get("skipped"),
        "blocked": m.get("blocked"),
        "pass_percentage": m.get("pass_percentage"),
        "duration_sec": m.get("total_duration_sec"),
    }


def record_history(branch: str, results_file: Path, history_file: Path, repo_root: Path, push: bool = True) -> list[dict]:
    results = json.loads(results_file.read_text(encoding="utf-8"))
    entry = build_history_entry(results)

    history = fetch_history(branch, history_file, repo_root) if push else (
        json.loads(history_file.read_text(encoding="utf-8")) if history_file.exists() else []
    )
    history = [h for h in history if h.get("execution_id") != entry["execution_id"]]
    history.append(entry)
    history_file.write_text(json.dumps(history, indent=2), encoding="utf-8")

    if not push:
        return history

    # Safe orphan-branch push with rebase/retry against concurrent runs
    for attempt in range(5):
        with tempfile.TemporaryDirectory() as tmp:
            wt = Path(tmp)
            wt_add = run_git(["worktree", "add", "--orphan", "-B", branch, str(wt)], repo_root)
            if wt_add.returncode != 0:
                break
            try:
                pull_res = run_git(["pull", "--rebase", "origin", branch], wt)
                existing = []
                hist_in_wt = wt / "history.json"
                if pull_res.returncode == 0 and hist_in_wt.exists():
                    existing = json.loads(hist_in_wt.read_text(encoding="utf-8"))
                merged = [h for h in existing if h.get("execution_id") != entry["execution_id"]]
                merged.append(entry)
                hist_in_wt.write_text(json.dumps(merged, indent=2), encoding="utf-8")
                run_git(["config", "user.name", "github-actions[bot]"], wt)
                run_git(["config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"], wt)
                run_git(["add", "history.json"], wt)
                run_git(["commit", "-m", f"Record E2E execution {entry['execution_id']}"], wt)
                push_res = run_git(["push", "origin", branch], wt)
                if push_res.returncode == 0:
                    return merged
            finally:
                run_git(["worktree", "remove", "--force", str(wt)], repo_root)
        time.sleep(2 * (attempt + 1))

    return history


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage persistent E2E execution history")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_fetch = sub.add_parser("fetch")
    p_fetch.add_argument("--branch", default="results-history")
    p_fetch.add_argument("--output", default="Test Results/JSON/history.json")

    p_rec = sub.add_parser("record")
    p_rec.add_argument("--branch", default="results-history")
    p_rec.add_argument("--results", default="Test Results/JSON/execution-results.json")
    p_rec.add_argument("--history", default="Test Results/JSON/history.json")
    p_rec.add_argument("--local-only", action="store_true")

    args = parser.parse_args()
    repo_root = Path(__file__).resolve().parents[3]

    if args.cmd == "fetch":
        fetch_history(args.branch, Path(args.output), repo_root)
    else:
        record_history(
            args.branch,
            Path(args.results),
            Path(args.history),
            repo_root,
            push=not args.local_only,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
