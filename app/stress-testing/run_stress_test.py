import csv
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "labmetrica-react"
TEST_DIR = Path(__file__).resolve().parent
DATA_FILES = [
    APP_DIR / "server" / "data" / "ingredients.csv",
    APP_DIR / "server" / "data" / "ingredients.json",
    APP_DIR / "server" / "data" / "stock.json",
]

# (users, spawn_rate, total_run_seconds_including_ramp)
# Ramp time = users / spawn_rate; hold time at target concurrency = 120s (2 minutes)
STAGES = [
    (100, 10, 130),
    (200, 20, 130),
    (300, 25, 132),
    (500, 25, 140),
    (1000, 50, 140),
]


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_health(url: str, timeout_s: float = 5.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout_s) as resp:
            return resp.status == 200
    except Exception:
        return False


def wait_for_health(url: str, node_proc: subprocess.Popen, timeout_s: float = 15.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if node_proc.poll() is not None:
            raise RuntimeError(f"Node server exited early with code {node_proc.returncode}")
        if check_health(url, timeout_s=2.0):
            return
        time.sleep(0.3)
    raise RuntimeError("Node server did not become healthy within timeout")


def read_stage_failure_rate(stats_csv: Path) -> tuple[int, int, float]:
    if not stats_csv.exists():
        return 0, 0, 100.0
    with open(stats_csv, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("Name") == "Aggregated":
                reqs = int(row.get("Request Count") or 0)
                fails = int(row.get("Failure Count") or 0)
                pct = (fails / reqs * 100.0) if reqs > 0 else 100.0
                return reqs, fails, pct
    return 0, 0, 100.0


def main() -> int:
    pre_hashes = {p.name: sha256_file(p) for p in DATA_FILES if p.exists()}
    print("Pre-test data checksums:", pre_hashes, flush=True)

    port = find_free_port()
    host_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env["PORT"] = str(port)

    server_log = open(TEST_DIR / "server.log", "w", encoding="utf-8")
    node_proc = subprocess.Popen(
        ["node", "server/index.js"],
        cwd=str(APP_DIR),
        env=env,
        stdout=server_log,
        stderr=subprocess.STDOUT,
    )

    stage_results = []
    locust_proc = None
    cpu_cores = psutil.cpu_count(logical=True) or 1

    try:
        wait_for_health(f"{host_url}/api/health", node_proc)
        print(f"Node.js server healthy on {host_url} (PID {node_proc.pid})", flush=True)

        ps_node = psutil.Process(node_proc.pid)
        ps_node.cpu_percent(interval=None)

        for users, spawn_rate, run_secs in STAGES:
            ramp_secs = users / spawn_rate
            print(
                f"\n=== Starting Stage: {users} VUs | spawn {spawn_rate}/s ({ramp_secs:.0f}s ramp + 120s hold = {run_secs}s) ===",
                flush=True,
            )

            prefix = f"stage_{users}"
            locust_cmd = [
                sys.executable,
                "-m",
                "locust",
                "-f",
                "locustfile.py",
                "--headless",
                "-u",
                str(users),
                "-r",
                str(spawn_rate),
                "-t",
                f"{run_secs}s",
                "--host",
                host_url,
                f"--csv={prefix}",
                f"--html={prefix}_report.html",
            ]

            locust_log = open(TEST_DIR / f"{prefix}_locust.log", "w", encoding="utf-8")
            locust_proc = subprocess.Popen(
                locust_cmd,
                cwd=str(TEST_DIR),
                stdout=locust_log,
                stderr=subprocess.STDOUT,
            )

            ps_locust = None
            try:
                ps_locust = psutil.Process(locust_proc.pid)
                ps_locust.cpu_percent(interval=None)
            except Exception:
                ps_locust = None

            metrics_path = TEST_DIR / f"resource_metrics_{prefix}.csv"
            start_ts = time.time()
            server_crashed = False

            with open(metrics_path, "w", newline="", encoding="utf-8") as mf:
                writer = csv.writer(mf)
                writer.writerow([
                    "elapsed_s",
                    "node_cpu_pct_raw",
                    "node_cpu_pct_normalized",
                    "node_rss_mb",
                    "node_vms_mb",
                    "locust_cpu_pct_raw",
                    "locust_rss_mb",
                    "system_cpu_pct",
                    "system_ram_pct",
                ])

                while locust_proc.poll() is None:
                    time.sleep(1.0)
                    if node_proc.poll() is not None:
                        server_crashed = True
                        break
                    raw_cpu = ps_node.cpu_percent(interval=None)
                    norm_cpu = raw_cpu / cpu_cores
                    mem = ps_node.memory_info()

                    loc_cpu = 0.0
                    loc_rss = 0.0
                    if ps_locust and ps_locust.is_running():
                        try:
                            loc_cpu = ps_locust.cpu_percent(interval=None)
                            loc_rss = ps_locust.memory_info().rss / (1024 * 1024)
                        except Exception:
                            pass

                    sys_cpu = psutil.cpu_percent(interval=None)
                    sys_ram = psutil.virtual_memory().percent
                    writer.writerow([
                        round(time.time() - start_ts, 2),
                        round(raw_cpu, 2),
                        round(norm_cpu, 2),
                        round(mem.rss / (1024 * 1024), 2),
                        round(mem.vms / (1024 * 1024), 2),
                        round(loc_cpu, 2),
                        round(loc_rss, 2),
                        round(sys_cpu, 2),
                        round(sys_ram, 2),
                    ])

            if server_crashed:
                if locust_proc.poll() is None:
                    locust_proc.terminate()
                locust_log.close()
                stage_results.append({
                    "users": users,
                    "spawn_rate": spawn_rate,
                    "run_secs": run_secs,
                    "status": "crashed",
                    "reason": f"Node server exited with code {node_proc.returncode}",
                })
                print(f"STOPPING: Node server crashed during {users}-user stage!", flush=True)
                break

            exit_code = locust_proc.wait()
            locust_log.close()
            reqs, fails, fail_pct = read_stage_failure_rate(TEST_DIR / f"{prefix}_stats.csv")
            healthy_after = check_health(f"{host_url}/api/health", timeout_s=5.0)

            stage_info = {
                "users": users,
                "spawn_rate": spawn_rate,
                "run_secs": run_secs,
                "ramp_secs": ramp_secs,
                "hold_secs": 120,
                "locust_exit_code": exit_code,
                "total_reqs": reqs,
                "failed_reqs": fails,
                "failure_pct": round(fail_pct, 4),
                "healthy_after": healthy_after,
                "status": "completed",
            }
            stage_results.append(stage_info)
            print(
                f"Stage {users} VUs complete: reqs={reqs}, fails={fails} ({fail_pct:.2f}%), healthy_after={healthy_after}",
                flush=True,
            )

            # Stop escalating if server became unstable (>10% failure rate or health check failed)
            if not healthy_after or fail_pct > 10.0:
                stage_info["status"] = "unstable_stop"
                stage_info["reason"] = (
                    "Health check failed after stage"
                    if not healthy_after
                    else f"Failure rate {fail_pct:.2f}% exceeded 10% stability threshold"
                )
                print(f"STOPPING escalation: {stage_info['reason']}", flush=True)
                break

            # Brief cooldown between stages for socket cleanup
            if users != STAGES[-1][0]:
                time.sleep(5.0)

        post_hashes = {p.name: sha256_file(p) for p in DATA_FILES if p.exists()}
        integrity_ok = pre_hashes == post_hashes
        summary = {
            "host_url": host_url,
            "cpu_cores": cpu_cores,
            "pre_hashes": pre_hashes,
            "post_hashes": post_hashes,
            "integrity_ok": integrity_ok,
            "stages": stage_results,
        }
        (TEST_DIR / "stage_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print("\nStress test complete. Integrity OK:", integrity_ok, flush=True)
        return 0 if integrity_ok else 2
    finally:
        if locust_proc and locust_proc.poll() is None:
            locust_proc.terminate()
        node_proc.terminate()
        try:
            node_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            node_proc.kill()
        server_log.close()


if __name__ == "__main__":
    raise SystemExit(main())
