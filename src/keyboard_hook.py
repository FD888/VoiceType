"""Global keyboard hook with key suppression."""

import logging
import threading
from typing import Callable, Optional

import keyboard

logger = logging.getLogger(__name__)


class KeyboardHook:
    """
    Global keyboard hook that suppresses the hotkey during recording.
    Uses 'keyboard' library for proper key suppression on Windows.
    """

    def __init__(
        self,
        on_press_callback: Optional[Callable[[], None]] = None,
        on_release_callback: Optional[Callable[[], None]] = None,
        hotkey: str = "num_decimal",
    ):
        self._on_press = on_press_callback
        self._on_release = on_release_callback
        self._hotkey = hotkey
        self._is_pressed = False
        self._running = False
        self._hook = None
        self._target_scan_code: Optional[int] = None

    def set_hotkey(self, hotkey: str) -> None:
        """Change the hotkey."""
        self._hotkey = hotkey
        self._target_scan_code = self._get_scan_code()
        logger.info(f"Hotkey changed to: {hotkey} (scan: {self._target_scan_code})")

    def _get_scan_code(self) -> Optional[int]:
        """Get scan code for the hotkey."""
        hotkey = self._hotkey

        # Direct scan code format: scan_XXX
        if hotkey.startswith("scan_"):
            try:
                return int(hotkey.split("_")[1])
            except:
                pass

        # Predefined mappings
        scan_codes = {
            "num_decimal": 83,
            "num_insert": 82,
            "num_0": 82,
            "num_1": 79,
            "num_2": 80,
            "num_3": 81,
            "num_4": 75,
            "num_5": 76,
            "num_6": 77,
            "num_7": 71,
            "num_8": 72,
            "num_9": 73,
            "num_divide": 53,
            "num_multiply": 55,
            "num_subtract": 74,
            "num_add": 78,
            "insert": 82,
            "pause": 69,
            "scroll_lock": 70,
            "f13": 100,
            "f14": 101,
            "f15": 102,
        }

        if hotkey in scan_codes:
            return scan_codes[hotkey]

        # VK code format: vk_XXX
        if hotkey.startswith("vk_"):
            try:
                vk = int(hotkey.split("_")[1])
                vk_to_scan = {
                    110: 83, 96: 82, 97: 79, 98: 80, 99: 81,
                    100: 75, 101: 76, 102: 77, 103: 71, 104: 72,
                    105: 73, 111: 53, 106: 55, 109: 74, 107: 78,
                    45: 82, 19: 69, 145: 70,
                }
                return vk_to_scan.get(vk)
            except:
                pass

        return None

    def _on_key_event(self, event) -> bool:
        """
        Handle keyboard events.
        Returns False to suppress the key.
        """
        # Check if this is our target key by scan code
        if self._target_scan_code is None:
            return True

        if event.scan_code != self._target_scan_code:
            return True  # Not our key

        # Handle press/release
        if event.event_type == "down":
            if not self._is_pressed:
                self._is_pressed = True
                logger.debug(f"Recording started (key suppressed)")
                if self._on_press:
                    threading.Thread(target=self._on_press, daemon=True).start()
            return False  # SUPPRESS - don't let the key through

        elif event.event_type == "up":
            if self._is_pressed:
                self._is_pressed = False
                logger.debug(f"Recording stopped")
                if self._on_release:
                    threading.Thread(target=self._on_release, daemon=True).start()
            return False  # SUPPRESS

        return False

    def start(self) -> None:
        """Start listening for keyboard events."""
        if self._running:
            return

        self._target_scan_code = self._get_scan_code()
        if self._target_scan_code is None:
            logger.warning(f"Unknown hotkey: {self._hotkey}, using scan code 83 (Numpad .)")
            self._target_scan_code = 83

        # Hook with suppression
        self._hook = keyboard.hook(self._on_key_event, suppress=True)
        self._running = True
        logger.info(f"Keyboard hook started (scan code: {self._target_scan_code})")

    def stop(self) -> None:
        """Stop listening for keyboard events."""
        if not self._running:
            return

        if self._hook:
            keyboard.unhook(self._hook)
            self._hook = None

        self._running = False
        self._is_pressed = False
        logger.info("Keyboard hook stopped")

    def restart(self) -> None:
        """Restart the keyboard hook."""
        self.stop()
        self.start()

    @property
    def is_running(self) -> bool:
        return self._running
