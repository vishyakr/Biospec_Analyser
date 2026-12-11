import csv
import hashlib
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


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wait_for_health(url: str, node_proc: subprocess.Popen, timeout_s: float = 15.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if node_proc.poll() is not None:
            raise RuntimeError(f"Node server exited early with code {node_proc.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError("Node server did not become healthy within timeout")


def main() -> int:
    pre_hashes = {p.name: sha256_file(p) for p in DATA_FILES if p.exists()}
    print("Pre-test data checksums:", pre_hashes)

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

    locust_proc = None
    try:
        wait_for_health(f"{host_url}/api/health", node_proc)
        print(f"Node.js server healthy on {host_url} (PID {node_proc.pid})")

        ps_node = psutil.Process(node_proc.pid)
        ps_node.cpu_percent(interval=None)

        locust_cmd = [
            sys.executable,
            "-m",
            "locust",
            "-f",
            "locustfile.py",
            "--headless",
            "-u",
            "100",
            "-r",
            "10",
            "-t",
            "1m",
            "--host",
            host_url,
            "--csv=results",
            "--html=locust_report.html",
        ]
        locust_log = open(TEST_DIR / "locust.log", "w", encoding="utf-8")
        locust_proc = subprocess.Popen(
            locust_cmd,
            cwd=str(TEST_DIR),
            stdout=locust_log,
            stderr=subprocess.STDOUT,
        )

        metrics_path = TEST_DIR / "resource_metrics.csv"
        start_ts = time.time()
        cpu_cores = psutil.cpu_count(logical=True) or 1

        with open(metrics_path, "w", newline="", encoding="utf-8") as mf:
            writer = csv.writer(mf)
            writer.writerow([
                "elapsed_s",
                "node_cpu_pct_raw",
                "node_cpu_pct_normalized",
                "node_rss_mb",
                "node_vms_mb",
                "system_cpu_pct",
                "system_ram_pct",
            ])

            while locust_proc.poll() is None:
                time.sleep(1.0)
                if node_proc.poll() is not None:
                    raise RuntimeError(f"Node server crashed mid-test with code {node_proc.returncode}")
                raw_cpu = ps_node.cpu_percent(interval=None)
                norm_cpu = raw_cpu / cpu_cores
                mem = ps_node.memory_info()
                sys_cpu = psutil.cpu_percent(interval=None)
                sys_ram = psutil.virtual_memory().percent
                writer.writerow([
                    round(time.time() - start_ts, 2),
                    round(raw_cpu, 2),
                    round(norm_cpu, 2),
                    round(mem.rss / (1024 * 1024), 2),
                    round(mem.vms / (1024 * 1024), 2),
                    round(sys_cpu, 2),
                    round(sys_ram, 2),
                ])

        exit_code = locust_proc.wait()
        locust_log.close()
        print(f"Locust finished with exit code {exit_code}")

        post_hashes = {p.name: sha256_file(p) for p in DATA_FILES if p.exists()}
        print("Post-test data checksums:", post_hashes)
        if pre_hashes != post_hashes:
            print("WARNING: Data checksums changed during test!", file=sys.stderr)
            return 2

        print("Data integrity verified: 100% unchanged.")
        return exit_code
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
