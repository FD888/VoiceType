"""Insert text into active application."""

import logging
import time

import pyperclip
import keyboard

logger = logging.getLogger(__name__)


def insert_text(text: str) -> None:
    """
    Insert text into the currently focused text field.

    Uses clipboard + Ctrl+V for reliable insertion across applications,
    including terminals (CMD, PowerShell).
    """
    if not text:
        logger.warning("No text to insert")
        return

    # Save current clipboard
    try:
        old_clipboard = pyperclip.paste()
    except Exception:
        old_clipboard = None

    try:
        # Copy text to clipboard
        pyperclip.copy(text)

        # Small delay to ensure clipboard is ready
        time.sleep(0.05)

        # Use keyboard library for more reliable Ctrl+V
        # This works better in terminals
        keyboard.send('ctrl+v')

        logger.info(f"Inserted: {text[:30]}...")

    except Exception as e:
        logger.error(f"Failed to insert text: {e}")

    finally:
        # Restore clipboard after a delay
        if old_clipboard is not None:
            time.sleep(0.15)
            try:
                pyperclip.copy(old_clipboard)
            except Exception:
                pass
