"""Insert text into active application."""

import logging
import time

import pyperclip
from pynput.keyboard import Controller, Key

logger = logging.getLogger(__name__)

_controller = Controller()


def insert_text(text: str) -> None:
    """
    Insert text into the currently focused text field.
    Uses clipboard + Ctrl+V for reliable insertion across applications.
    """
    if not text:
        logger.warning("No text to insert")
        return

    try:
        old_clipboard = pyperclip.paste()
    except Exception:
        old_clipboard = None

    try:
        pyperclip.copy(text)
        time.sleep(0.05)

        with _controller.pressed(Key.ctrl):
            _controller.press('v')
            _controller.release('v')

        logger.info(f"Inserted: {text[:50]}...")

    except Exception as e:
        logger.error(f"Failed to insert text: {e}")

    finally:
        if old_clipboard is not None:
            time.sleep(0.15)
            try:
                pyperclip.copy(old_clipboard)
            except Exception:
                pass
