def collect_browser_console_logs(driver) -> list[dict]:
    """Collect browser console entries cleanly without raising if unsupported."""
    if driver is None:
        return []
    try:
        entries = driver.get_log("browser")
        return [
            {
                "level": e.get("level", ""),
                "source": e.get("source", ""),
                "message": e.get("message", ""),
                "timestamp": e.get("timestamp", 0),
            }
            for e in entries
        ]
    except Exception:
        return []


def format_console_logs(entries: list[dict]) -> str:
    if not entries:
        return "(no browser console logs captured)"
    return "\n".join(
        f"[{e.get('level')}] ({e.get('source')}) {e.get('message')}" for e in entries
    )
