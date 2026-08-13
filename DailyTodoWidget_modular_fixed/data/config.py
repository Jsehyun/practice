import json
from datetime import date, timedelta

from config.constants import CONFIG_FILE, TEST_STREAK_DAYS


def default_config():
    return {
        "position_locked": False,
        "size_percent": 100,
        "opacity": 100,
        "dark_mode": False,
        "completed_dates": [],
        "x": None,
        "y": None,
    }


def load_config():
    defaults = default_config()
    if not CONFIG_FILE.exists():
        config = defaults
    else:
        try:
            config = {
                **defaults,
                **json.loads(CONFIG_FILE.read_text(encoding="utf-8")),
            }
        except (OSError, json.JSONDecodeError):
            config = defaults

    if TEST_STREAK_DAYS >= 2:
        test_dates = [
            (date.today() - timedelta(days=offset)).isoformat()
            for offset in range(TEST_STREAK_DAYS - 1, 0, -1)
        ]
        config["completed_dates"] = sorted(
            set(config["completed_dates"]) | set(test_dates)
        )

    return config


def save_config(config):
    CONFIG_FILE.write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
