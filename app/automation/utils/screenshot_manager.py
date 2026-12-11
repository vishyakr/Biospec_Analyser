import re
from datetime import datetime, timezone
from pathlib import Path
from config.settings import SCREENSHOTS_DIR, TEST_RESULTS_DIR, Settings


def sanitize_filename(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_")


def capture_failure_screenshot(driver, test_id: str, test_name: str) -> list[str]:
    """Save screenshot to both screenshots/ and Test Results/Screenshots/."""
    saved_paths: list[str] = []
    if driver is None:
        return saved_paths
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    exec_id = sanitize_filename(Settings.EXECUTION_ID)
    safe_id = sanitize_filename(test_id)
    safe_name = sanitize_filename(test_name)[:60]
    filename = f"{safe_id}_{exec_id}_{safe_name}_{ts}.png"

    for folder in (SCREENSHOTS_DIR, TEST_RESULTS_DIR / "Screenshots"):
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / filename
        try:
            if driver.save_screenshot(str(dest)):
                saved_paths.append(str(dest))
        except Exception:
            pass
    return saved_paths
