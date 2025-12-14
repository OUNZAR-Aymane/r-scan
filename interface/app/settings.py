"""
Persistent application settings stored in a JSON file.
"""
import json
import os

SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "settings.json")

# Default settings
DEFAULTS = {
    "video_dir": os.path.abspath("video_clips"),
    "screenshot_dir": os.path.abspath("screenshots"),
    "csv_dir": os.path.abspath("csv"),
    "grid_size_h": 64,
    "grid_size_w": 64,
    "kx": 3,
    "ky": 3,
}

_settings: dict = {}


def load() -> dict:
    """Load settings from file, falling back to defaults."""
    global _settings
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                _settings = json.load(f)
        except (json.JSONDecodeError, IOError):
            _settings = {}
    else:
        _settings = {}
    # Merge with defaults for any missing keys
    for key, value in DEFAULTS.items():
        _settings.setdefault(key, value)
    return _settings


def save() -> None:
    """Persist current settings to the JSON file."""
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(_settings, f, indent=2)


def get(key: str, default=None):
    """Get a setting value."""
    return _settings.get(key, DEFAULTS.get(key, default))


def set(key: str, value) -> None:
    """Set a setting value (call save() to persist)."""
    _settings[key] = value
