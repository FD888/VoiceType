"""Persistent storage for settings and history."""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Storage directory
STORAGE_DIR = Path.home() / ".voicetype"
SETTINGS_FILE = STORAGE_DIR / "settings.json"
HISTORY_FILE = STORAGE_DIR / "history.json"

# Default settings
DEFAULT_SETTINGS = {
    "hotkey": "num_decimal",  # numpad .
    "whisper_model": "small",
    "whisper_device": "cpu",
    "whisper_language": "ru",
    "auto_paste": True,
    "auto_copy": True,
    "show_overlay": True,
    "overlay_position": "bottom-right",
    "max_history": 100,
    "start_minimized": True,
}

# Available hotkeys
AVAILABLE_HOTKEYS = {
    "num_decimal": "Numpad . (Del)",
    "num_insert": "Numpad 0 (Ins)",
    "scroll_lock": "Scroll Lock",
    "pause": "Pause/Break",
    "f13": "F13",
    "f14": "F14",
    "f15": "F15",
    "insert": "Insert",
}


class Storage:
    """Manages persistent storage."""

    def __init__(self):
        self._ensure_storage_dir()
        self._settings = self._load_settings()
        self._history = self._load_history()

    def _ensure_storage_dir(self) -> None:
        """Create storage directory if not exists."""
        STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    def _load_settings(self) -> dict:
        """Load settings from file."""
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    # Merge with defaults (in case new settings added)
                    return {**DEFAULT_SETTINGS, **saved}
            except Exception as e:
                logger.error(f"Failed to load settings: {e}")
        return DEFAULT_SETTINGS.copy()

    def _save_settings(self) -> None:
        """Save settings to file."""
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self._settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save settings: {e}")

    def _load_history(self) -> list:
        """Load history from file."""
        if HISTORY_FILE.exists():
            try:
                with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load history: {e}")
        return []

    def _save_history(self) -> None:
        """Save history to file."""
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self._history, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Failed to save history: {e}")

    # Settings methods
    def get(self, key: str, default: Any = None) -> Any:
        """Get setting value."""
        return self._settings.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """Set setting value."""
        self._settings[key] = value
        self._save_settings()

    def get_all_settings(self) -> dict:
        """Get all settings."""
        return self._settings.copy()

    def update_settings(self, settings: dict) -> None:
        """Update multiple settings."""
        self._settings.update(settings)
        self._save_settings()

    # History methods
    def add_to_history(self, text: str, duration: float = 0) -> dict:
        """Add transcription to history."""
        entry = {
            "id": len(self._history) + 1,
            "text": text,
            "timestamp": datetime.now().isoformat(),
            "duration": round(duration, 1),
        }
        self._history.insert(0, entry)  # Add to beginning

        # Trim to max size
        max_size = self._settings.get("max_history", 100)
        if len(self._history) > max_size:
            self._history = self._history[:max_size]

        self._save_history()
        return entry

    def get_history(self) -> list:
        """Get all history entries."""
        return self._history.copy()

    def delete_from_history(self, entry_id: int) -> bool:
        """Delete entry from history by ID."""
        for i, entry in enumerate(self._history):
            if entry.get("id") == entry_id:
                self._history.pop(i)
                self._save_history()
                return True
        return False

    def clear_history(self) -> None:
        """Clear all history."""
        self._history = []
        self._save_history()


# Global instance
storage = Storage()
