# config_loader.py
# Reads settings.cfg (simple "key = value" lines, "#" starts a comment line).

SETTINGS_FILE = "settings.cfg"

KNOWN_KEYS = [
    "service_interval_km",
    "warn_at_percent",
    "report_title",
    "history_file",
    "log_file",
    "mileage_unit",
]


def load_settings(path: str | None = None) -> dict[str, str]:
    """Read known keys from the settings file. Values stay strings."""
    settings = {}
    with open(path or SETTINGS_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            # Split once: a value may itself contain "=".
            key, value = (part.strip() for part in line.split("=", 1))
            if key in KNOWN_KEYS:
                settings[key] = value
    return settings


def get_int(settings: dict[str, str], key: str, fallback: int) -> int:
    """Return settings[key] as an int, or fallback if missing or not a number."""
    try:
        return int(settings[key])
    except (KeyError, ValueError):
        return fallback
