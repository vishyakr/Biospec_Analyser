import json
from pathlib import Path
from config.settings import DATA_DIR

_REGISTRY = json.loads((DATA_DIR / "test_case_registry.json").read_text(encoding="utf-8"))


def get_cases_by_category(category: str) -> list[dict]:
    return [c for c in _REGISTRY if c["category"] == category]
