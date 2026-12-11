import logging
from datetime import datetime, timezone
from pathlib import Path
from config.settings import LOGS_DIR, TEST_RESULTS_DIR, Settings


def get_logger(name: str = "labmetrica.e2e") -> logging.Logger:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (TEST_RESULTS_DIR / "Logs").mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] [%(name)s] %(message)s")

    log_file = LOGS_DIR / f"automation_{Settings.EXECUTION_ID}.log"
    fh = logging.FileHandler(log_file, encoding="utf-8")
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(sh)
    return logger


def save_failure_log(test_id: str, content: str) -> str:
    (TEST_RESULTS_DIR / "Logs").mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_path = TEST_RESULTS_DIR / "Logs" / f"{test_id}_{Settings.EXECUTION_ID}_{ts}.log"
    out_path.write_text(content, encoding="utf-8")
    return str(out_path)
