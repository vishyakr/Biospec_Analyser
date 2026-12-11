import argparse
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from config.settings import validate_live_base_url, Settings  # noqa: E402
from utils.driver_factory import create_driver  # noqa: E402
from utils.wait_utils import wait_document_ready  # noqa: E402


def verify_deployment(
    base_url: str,
    api_base_url: str = "",
    retries: int = 12,
    interval_sec: int = 10,
    verify_browser_render: bool = True,
    allow_localhost: bool | None = None,
) -> dict:
    live_url = validate_live_base_url(base_url, allow_localhost=allow_localhost)
    api_url = (api_base_url or "").strip().rstrip("/")

    diagnostics = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "base_url": live_url,
        "api_base_url": api_url or None,
        "attempts": 0,
        "http_status": None,
        "response_time_ms": None,
        "html_valid": False,
        "js_assets": [],
        "css_assets": [],
        "asset_failures": [],
        "react_rendered": False,
        "backend_reachable": None,
        "backend_status_code": None,
        "errors": [],
        "status": "FAILED",
    }

    html_text = ""
    for attempt in range(1, retries + 1):
        diagnostics["attempts"] = attempt
        t0 = time.perf_counter()
        try:
            resp = requests.get(live_url, timeout=15)
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            diagnostics["http_status"] = resp.status_code
            diagnostics["response_time_ms"] = elapsed_ms
            if resp.status_code == 200 and "<div id=\"root\">" in resp.text:
                html_text = resp.text
                diagnostics["html_valid"] = True
                break
            diagnostics["errors"].append(
                f"Attempt {attempt}: HTTP {resp.status_code}, root div present={ '<div id=\"root\">' in resp.text }"
            )
        except Exception as exc:
            diagnostics["errors"].append(f"Attempt {attempt}: {type(exc).__name__}: {exc}")

        if attempt < retries:
            time.sleep(interval_sec)

    if not diagnostics["html_valid"]:
        return diagnostics

    # Extract JS and CSS assets from built HTML
    js_srcs = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html_text)
    css_hrefs = re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]+href=["\']([^"\']+)["\']', html_text)
    if not css_hrefs:
        css_hrefs = re.findall(r'<link[^>]+href=["\']([^"\']+\.css[^"\']*)["\']', html_text)

    for src in js_srcs:
        asset_url = urljoin(live_url, src)
        try:
            r = requests.get(asset_url, timeout=15)
            entry = {"url": asset_url, "status": r.status_code, "bytes": len(r.content)}
            diagnostics["js_assets"].append(entry)
            if r.status_code != 200 or len(r.content) == 0:
                diagnostics["asset_failures"].append(entry)
        except Exception as exc:
            entry = {"url": asset_url, "status": 0, "error": str(exc)}
            diagnostics["js_assets"].append(entry)
            diagnostics["asset_failures"].append(entry)

    for href in css_hrefs:
        asset_url = urljoin(live_url, href)
        try:
            r = requests.get(asset_url, timeout=15)
            entry = {"url": asset_url, "status": r.status_code, "bytes": len(r.content)}
            diagnostics["css_assets"].append(entry)
            if r.status_code != 200 or len(r.content) == 0:
                diagnostics["asset_failures"].append(entry)
        except Exception as exc:
            entry = {"url": asset_url, "status": 0, "error": str(exc)}
            diagnostics["css_assets"].append(entry)
            diagnostics["asset_failures"].append(entry)

    is_vite_dev = "/@vite/client" in html_text
    if not js_srcs or (not css_hrefs and not is_vite_dev):
        diagnostics["errors"].append(
            f"Expected JS and CSS assets in HTML; found js={len(js_srcs)}, css={len(css_hrefs)}"
        )

    # Verify React renders in headless browser
    if verify_browser_render and not diagnostics["asset_failures"]:
        driver = None
        try:
            driver = create_driver()
            driver.get(live_url)
            wait_document_ready(driver, timeout=20)
            root_html = driver.execute_script(
                "var r = document.getElementById('root'); return r ? r.innerHTML : '';"
            )
            diagnostics["react_rendered"] = bool(root_html and len(root_html.strip()) > 20)
            if not diagnostics["react_rendered"]:
                diagnostics["errors"].append("React #root mounted empty DOM.")
        except Exception as exc:
            diagnostics["errors"].append(f"Browser render check failed: {type(exc).__name__}: {exc}")
        finally:
            if driver is not None:
                driver.quit()
    else:
        diagnostics["react_rendered"] = True if not verify_browser_render else False

    # Verify backend API if configured
    if api_url:
        try:
            health_resp = requests.get(f"{api_url}/api/health", timeout=10)
            diagnostics["backend_status_code"] = health_resp.status_code
            diagnostics["backend_reachable"] = health_resp.status_code == 200
            if health_resp.status_code != 200:
                diagnostics["errors"].append(
                    f"Configured API backend returned HTTP {health_resp.status_code} on /api/health"
                )
        except Exception as exc:
            diagnostics["backend_reachable"] = False
            diagnostics["errors"].append(f"Configured API backend unreachable: {exc}")

    overall_ok = (
        diagnostics["http_status"] == 200
        and diagnostics["html_valid"]
        and len(diagnostics["js_assets"]) >= 1
        and (len(diagnostics["css_assets"]) >= 1 or is_vite_dev)
        and len(diagnostics["asset_failures"]) == 0
        and diagnostics["react_rendered"]
        and (diagnostics["backend_reachable"] is not False)
    )
    diagnostics["status"] = "PASSED" if overall_ok else "FAILED"
    return diagnostics


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify live GitHub Pages deployment")
    parser.add_argument("--base-url", default=Settings.BASE_URL)
    parser.add_argument("--api-base-url", default=Settings.API_BASE_URL)
    parser.add_argument("--retries", type=int, default=12)
    parser.add_argument("--interval", type=int, default=10)
    parser.add_argument("--skip-browser", action="store_true")
    parser.add_argument("--allow-localhost", action="store_true")
    parser.add_argument("--output", default="Test Results/JSON/deployment-diagnostics.json")
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        diag = verify_deployment(
            base_url=args.base_url,
            api_base_url=args.api_base_url,
            retries=args.retries,
            interval_sec=args.interval,
            verify_browser_render=not args.skip_browser,
            allow_localhost=True if args.allow_localhost else None,
        )
    except Exception as exc:
        diag = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "base_url": args.base_url,
            "status": "FAILED",
            "errors": [str(exc)],
        }

    out_path.write_text(json.dumps(diag, indent=2), encoding="utf-8")
    print(json.dumps(diag, indent=2))
    return 0 if diag.get("status") == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
